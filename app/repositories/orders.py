from datetime import datetime
from decimal import Decimal

from app.db import Connection, to_utc
from app.domain.models import OrderLine


class OrderRepository:
    def __init__(self, conn: Connection) -> None:
        self._conn = conn

    def add(self, order_id: str, outlet_id: str, rep_id: str, status: str,
            total: Decimal, created_at: datetime, lines: list[OrderLine]) -> None:
        self._conn.execute(
            """INSERT INTO orders (id, outlet_id, sales_rep_id, status,
                                   total_amount, created_at)
               VALUES (%s,%s,%s,%s,%s,%s)""",
            (order_id, outlet_id, rep_id, status, total, to_utc(created_at)),
        )
        # PyMySQL sends this as one multi-row INSERT
        self._conn.executemany(
            """INSERT INTO order_items (order_id, sku_code, qty, unit_price)
               VALUES (%s,%s,%s,%s)""",
            [(order_id, l.sku_code, l.qty, l.unit_price) for l in lines],
        )
