from app.db import Connection
from app.domain.models import SalesRep


class SalesRepRepository:
    def __init__(self, conn: Connection) -> None:
        self._conn = conn

    def get(self, rep_id: str) -> SalesRep | None:
        row = self._conn.execute(
            "SELECT id, distributor_id FROM sales_reps WHERE id = %s", (rep_id,)
        ).fetchone()
        return SalesRep(**row) if row else None
