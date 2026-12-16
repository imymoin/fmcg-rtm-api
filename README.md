# FMCG Route-to-Market API

REST API for a field sales rep's day: beat plan, geofenced store check-in and transactional order capture.
Python 3.11+ · FastAPI · MySQL 8 · PyMySQL (plain SQL, no ORM).

## Setup and run

```bash
docker compose up -d --wait                 # MySQL on :3306
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py                              # schema + demo data (resets existing data)
uvicorn app.main:app --reload               # http://localhost:8000/docs
pytest                                      # uses a separate rtm_test database, created automatically
```

On Windows activate with `.venv\Scripts\activate`. Without Docker, point `DATABASE_URL` and
`TEST_DATABASE_URL` at your own MySQL 8 after running this as `root`:

```sql
CREATE DATABASE rtm;
CREATE USER 'rtm'@'localhost' IDENTIFIED BY 'rtm';
GRANT ALL PRIVILEGES ON rtm.* TO 'rtm'@'localhost';
GRANT ALL PRIVILEGES ON rtm_test.* TO 'rtm'@'localhost';
```

Variables are listed in
`.env.example`; export them in your shell (the app does not load `.env` files).

## Architecture

```
app/api/           routes (thin controllers) and dependency wiring
app/services/      BeatPlannerService, VisitService, OrderService, NoteParserService
app/domain/        Haversine, OutletDistanceSorter, GeofenceValidator, entities (no I/O)
app/repositories/  all SQL: one class per aggregate
db/schema.sql      tables, constraints, indexes
seed.py            single-command seed
```

A request goes route → service → repositories. Routes only parse input. Services hold the business
rules and own the transaction boundary. Repositories receive a connection, so several of them can
take part in one transaction. Services are assembled in `create_app()` and receive their
dependencies through the constructor.

Build order (see `git log`): schema → seed → beat plan → check-in → orders → note parsing → tests → docs.

## Key decisions

**Atomic orders.** `OrderService.place_order` runs inside one `conn.transaction()` (`BEGIN` … `COMMIT`,
`ROLLBACK` on any exception). Connections use `autocommit=True`, so no transaction is implicit, and
`READ COMMITTED` isolation, so reads after a lock wait see committed data.

**Concurrency.** Checking and then updating is unsafe under parallel requests, so the outlet row and then
the product rows are locked with `SELECT ... FOR UPDATE`. SKUs are locked in `sku_code` order to avoid
deadlocks. `CHECK (stock_qty >= 0)` is a second line of defence.

**No N+1.** All SKUs are fetched with one `IN (...)` query; items go in one multi-row `INSERT` and stock is
deducted with one `UPDATE ... CASE`; `visited_today` for a whole beat is a single query. The query count
does not grow with the number of items or outlets.

**Money** is `NUMERIC(12,2)` in the database and `Decimal` in Python; it becomes a JSON number only in the response.

**"Today"** is a calendar day in `APP_TIMEZONE` (default `Asia/Kolkata`), not UTC. Timestamps are stored
as UTC in `DATETIME(6)` and filtered by a half-open range so the index is usable.

**IDs** are strings (binary collation, so they are case-sensitive), to match the sample payloads (`rep_1`, `out_1`, `beat_101`).

**Schema.** One beat per rep per weekday (unique constraint). Products carry `distributor_id`, because
stock is held at distributor level; `sku_code` is globally unique, as specified.

**Errors** always have the shape `{"error": CODE, "message": text}`.

| Status | Codes |
|---|---|
| 400 | `VALIDATION_ERROR`, `OUT_OF_GEOFENCE`, `CHECK_IN_REQUIRED`, `UNKNOWN_SKU`, `INSUFFICIENT_STOCK`, `CREDIT_LIMIT_EXCEEDED`, `DISTRIBUTOR_MISMATCH` |
| 404 | `REP_NOT_FOUND`, `OUTLET_NOT_FOUND` |
| 502 / 503 | `LLM_REQUEST_FAILED`, `LLM_NOT_CONFIGURED` |

FastAPI's default 422 is remapped to 400 for consistency.

### Edge cases and assumptions
- Exactly 500 m is accepted, and an order that reaches the credit limit exactly is allowed.
- The unrounded distance is compared; rounding is only for display.
- `lat` and `lng` must be sent together. Without them outlets are ordered by id and the distance is `null`.
- No beat on that date returns `200` with `"beat": null`.
- `visited_today` refers to the requested `date`, for this rep.
- Repeated SKUs in one order are summed before the stock check.
- Unit prices come from the database, never from the client.
- A rep may check in at any outlet of their own distributor, even outside today's beat (cover visits).
- Rejected orders are not stored: the request fails with no database changes. The `REJECTED` status is
  allowed by the schema for a future audit trail.

### Known limitations
- No idempotency key, so a retried `POST /orders` creates a second order. This would be the next addition.
- One database connection per request; production would use a pool.
- Schema is a single SQL file; an evolving project would use migrations.
- Geofencing trusts the coordinates the device sends (no mock-location detection). No auth, per the brief.

## Dependencies

| Package | Why |
|---|---|
| FastAPI | Routing, OpenAPI docs; brings Pydantic for request validation |
| uvicorn | ASGI server |
| PyMySQL (`[rsa]`) | MySQL driver; plain SQL keeps locking explicit. `rsa` is needed for MySQL 8's default login |
| tzdata (Windows only) | Windows has no built-in timezone database |
| pytest | Test runner |
| httpx | Required by FastAPI's `TestClient` |

The LLM call uses the standard library (`urllib`), so it adds no package.

## Sample requests

```bash
B=http://localhost:8000/api/v1

# Beat plan, nearest first (2026-12-14 is a Monday)
curl "$B/reps/rep_1/beat-plan?date=2026-12-14&lat=28.7980&lng=76.1325"

# Check in (201)
curl -X POST $B/visits/check-in -H 'Content-Type: application/json' \
  -d '{"sales_rep_id":"rep_1","outlet_id":"out_1","lat":28.7980,"lng":76.1325}'

# Out of range (400 OUT_OF_GEOFENCE)
curl -X POST $B/visits/check-in -H 'Content-Type: application/json' \
  -d '{"sales_rep_id":"rep_1","outlet_id":"out_1","lat":28.8100,"lng":76.1325}'

# Order (201, total 2900) - check in first
curl -X POST $B/orders -H 'Content-Type: application/json' \
  -d '{"sales_rep_id":"rep_1","outlet_id":"out_1","items":[{"sku_code":"SKU-TEA-500G","qty":10},{"sku_code":"SKU-BISC-100G","qty":20}]}'

# Then this exceeds the credit limit (400)
curl -X POST $B/orders -H 'Content-Type: application/json' \
  -d '{"sales_rep_id":"rep_1","outlet_id":"out_1","items":[{"sku_code":"SKU-TEA-500G","qty":30}]}'
```

## Bonus: parse an order note

`POST /api/v1/orders/parse-note` works with any OpenAI-compatible API (Groq by default; OpenAI or
Ollama via `LLM_BASE_URL` and `LLM_MODEL`). Set `LLM_API_KEY` (any non-empty value for Ollama).

```bash
export LLM_API_KEY=...   # never commit this
curl -X POST http://localhost:8000/api/v1/orders/parse-note -H 'Content-Type: application/json' \
  -d '{"note":"City Corner store wants 10 packs of 500g tea and twenty 100g biscuit packs"}'
```

Expected response shape (illustrative; model output can vary):

```json
{"items":[{"sku_code":"SKU-TEA-500G","qty":10},{"sku_code":"SKU-BISC-100G","qty":20}],"unmatched":[]}
```

The endpoint only suggests lines and never places an order. The model's output is treated as untrusted:
unknown SKUs and non-positive quantities are moved to `unmatched`.
