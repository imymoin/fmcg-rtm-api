import psycopg

from app.domain.models import Product


class ProductRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def lock_by_sku(self, distributor_id: str, sku_codes: list[str]) -> dict[str, Product]:
        """Fetch and row-lock all requested SKUs in one query.

        ORDER BY gives every transaction the same lock order, preventing deadlocks.
        """
        rows = self._conn.execute(
            """SELECT sku_code, name, unit_price, stock_qty FROM products
               WHERE distributor_id = %s AND sku_code = ANY(%s)
               ORDER BY sku_code
               FOR UPDATE""",
            (distributor_id, sku_codes),
        ).fetchall()
        return {row["sku_code"]: Product(**row) for row in rows}

    def list_for_distributor(self, distributor_id: str) -> list[Product]:
        rows = self._conn.execute(
            """SELECT sku_code, name, unit_price, stock_qty FROM products
               WHERE distributor_id = %s ORDER BY sku_code""",
            (distributor_id,),
        ).fetchall()
        return [Product(**row) for row in rows]

    def deduct_stock(self, quantities: dict[str, int]) -> None:
        self._conn.execute(
            """UPDATE products AS p SET stock_qty = p.stock_qty - d.qty
               FROM unnest(%s::text[], %s::int[]) AS d(sku_code, qty)
               WHERE p.sku_code = d.sku_code""",
            (list(quantities), list(quantities.values())),
        )
