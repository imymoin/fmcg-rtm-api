from datetime import datetime
from decimal import Decimal

import psycopg

from app.domain.models import OrderLine


class OrderRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def add(self, order_id: str, outlet_id: str, rep_id: str, status: str,
            total: Decimal, created_at: datetime, lines: list[OrderLine]) -> None:
        self._conn.execute(
            """INSERT INTO orders (id, outlet_id, sales_rep_id, status,
                                   total_amount, created_at)
               VALUES (%s,%s,%s,%s,%s,%s)""",
            (order_id, outlet_id, rep_id, status, total, created_at),
        )
        self._conn.execute(
            """INSERT INTO order_items (order_id, sku_code, qty, unit_price)
               SELECT %s, * FROM unnest(%s::text[], %s::int[], %s::numeric[])""",
            (order_id, [l.sku_code for l in lines], [l.qty for l in lines],
             [l.unit_price for l in lines]),
        )
