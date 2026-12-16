CREATE TABLE IF NOT EXISTS distributors (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    region_code TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sales_reps (
    id             TEXT PRIMARY KEY,
    name           TEXT NOT NULL,
    phone          TEXT NOT NULL UNIQUE,
    distributor_id TEXT NOT NULL REFERENCES distributors(id)
);

CREATE TABLE IF NOT EXISTS beats (
    id           TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    sales_rep_id TEXT NOT NULL REFERENCES sales_reps(id),
    day_of_week  TEXT NOT NULL CHECK (day_of_week IN
        ('MONDAY','TUESDAY','WEDNESDAY','THURSDAY','FRIDAY','SATURDAY','SUNDAY')),
    UNIQUE (sales_rep_id, day_of_week)
);

CREATE TABLE IF NOT EXISTS outlets (
    id           TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    beat_id      TEXT NOT NULL REFERENCES beats(id),
    lat          DOUBLE PRECISION NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lng          DOUBLE PRECISION NOT NULL CHECK (lng BETWEEN -180 AND 180),
    credit_limit NUMERIC(12,2) NOT NULL CHECK (credit_limit >= 0),
    current_due  NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (current_due >= 0)
);
CREATE INDEX IF NOT EXISTS idx_outlets_beat ON outlets (beat_id);

CREATE TABLE IF NOT EXISTS products (
    id             TEXT PRIMARY KEY,
    distributor_id TEXT NOT NULL REFERENCES distributors(id),
    sku_code       TEXT NOT NULL UNIQUE,
    name           TEXT NOT NULL,
    unit_price     NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    stock_qty      INTEGER NOT NULL CHECK (stock_qty >= 0)
);

CREATE TABLE IF NOT EXISTS visits (
    id              TEXT PRIMARY KEY,
    sales_rep_id    TEXT NOT NULL REFERENCES sales_reps(id),
    outlet_id       TEXT NOT NULL REFERENCES outlets(id),
    lat             DOUBLE PRECISION NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lng             DOUBLE PRECISION NOT NULL CHECK (lng BETWEEN -180 AND 180),
    distance_meters DOUBLE PRECISION NOT NULL CHECK (distance_meters >= 0),
    checked_in_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_visits_rep_outlet_time
    ON visits (sales_rep_id, outlet_id, checked_in_at);

CREATE TABLE IF NOT EXISTS orders (
    id           TEXT PRIMARY KEY,
    outlet_id    TEXT NOT NULL REFERENCES outlets(id),
    sales_rep_id TEXT NOT NULL REFERENCES sales_reps(id),
    status       TEXT NOT NULL CHECK (status IN ('CONFIRMED','REJECTED')),
    total_amount NUMERIC(12,2) NOT NULL CHECK (total_amount >= 0),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS order_items (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id   TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    sku_code   TEXT NOT NULL REFERENCES products(sku_code),
    qty        INTEGER NOT NULL CHECK (qty > 0),
    unit_price NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    UNIQUE (order_id, sku_code)
);
