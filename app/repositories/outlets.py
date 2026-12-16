from decimal import Decimal

import psycopg

from app.domain.models import Beat, Outlet

_OUTLET_SELECT = """
    SELECT o.id, o.name, o.lat, o.lng, o.credit_limit, o.current_due, r.distributor_id
    FROM outlets o
    JOIN beats b ON b.id = o.beat_id
    JOIN sales_reps r ON r.id = b.sales_rep_id
"""


class BeatRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def find_for_day(self, rep_id: str, day_of_week: str) -> Beat | None:
        row = self._conn.execute(
            "SELECT id, name FROM beats WHERE sales_rep_id = %s AND day_of_week = %s",
            (rep_id, day_of_week),
        ).fetchone()
        return Beat(**row) if row else None


class OutletRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def list_by_beat(self, beat_id: str) -> list[Outlet]:
        rows = self._conn.execute(
            _OUTLET_SELECT + " WHERE o.beat_id = %s ORDER BY o.id", (beat_id,)
        ).fetchall()
        return [Outlet(**row) for row in rows]

    def get(self, outlet_id: str, *, for_update: bool = False) -> Outlet | None:
        query = _OUTLET_SELECT + " WHERE o.id = %s"
        if for_update:
            query += " FOR UPDATE OF o"
        row = self._conn.execute(query, (outlet_id,)).fetchone()
        return Outlet(**row) if row else None

    def add_due(self, outlet_id: str, amount: Decimal) -> None:
        self._conn.execute(
            "UPDATE outlets SET current_due = current_due + %s WHERE id = %s",
            (amount, outlet_id),
        )
