from app.db import Connection, placeholders
from app.domain.models import Product


class ProductRepository:
    def __init__(self, conn: Connection) -> None:
        self._conn = conn

    def lock_by_sku(self, distributor_id: str, sku_codes: list[str]) -> dict[str, Product]:
        """Fetch and row-lock all requested SKUs in one query.

        ORDER BY gives every transaction the same lock order, preventing deadlocks.
        """
        rows = self._conn.execute(
            f"""SELECT sku_code, name, unit_price, stock_qty
               FROM products FORCE INDEX (uq_products_sku)
               WHERE distributor_id = %s AND sku_code IN ({placeholders(sku_codes)})
               ORDER BY sku_code
               FOR UPDATE""",
            (distributor_id, *sku_codes),
        ).fetchall()
        return {row["sku_code"]: Product(**row) for row in rows}

    def list_catalog(self) -> list[Product]:
        rows = self._conn.execute(
            """SELECT sku_code, name, unit_price, stock_qty FROM products
               ORDER BY sku_code"""
        ).fetchall()
        return [Product(**row) for row in rows]

    def deduct_stock(self, quantities: dict[str, int]) -> None:
        cases = " ".join(["WHEN %s THEN %s"] * len(quantities))
        skus = list(quantities)
        self._conn.execute(
            f"""UPDATE products
               SET stock_qty = stock_qty - CASE sku_code {cases} END
               WHERE sku_code IN ({placeholders(skus)})""",
            (*[value for pair in quantities.items() for value in pair], *skus),
        )
