from datetime import datetime

from app.db import Connection, placeholders, to_utc


class VisitRepository:
    def __init__(self, conn: Connection) -> None:
        self._conn = conn

    def add(self, visit_id: str, rep_id: str, outlet_id: str, lat: float, lng: float,
            distance_meters: float, checked_in_at: datetime) -> None:
        self._conn.execute(
            """INSERT INTO visits (id, sales_rep_id, outlet_id, lat, lng,
                                   distance_meters, checked_in_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (visit_id, rep_id, outlet_id, lat, lng, distance_meters, to_utc(checked_in_at)),
        )

    def visited_outlet_ids(self, rep_id: str, outlet_ids: list[str],
                           start: datetime, end: datetime) -> set[str]:
        """One query for the whole beat (no per-outlet lookups)."""
        if not outlet_ids:
            return set()
        rows = self._conn.execute(
            f"""SELECT DISTINCT outlet_id FROM visits
               WHERE sales_rep_id = %s AND outlet_id IN ({placeholders(outlet_ids)})
                 AND checked_in_at >= %s AND checked_in_at < %s""",
            (rep_id, *outlet_ids, to_utc(start), to_utc(end)),
        ).fetchall()
        return {row["outlet_id"] for row in rows}
