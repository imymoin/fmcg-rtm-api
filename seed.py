"""Reset the database and load demo data:  python seed.py

Drops existing RTM tables first, so it is safe to re-run but destroys data.
"""
from decimal import Decimal
from pathlib import Path

import psycopg

from app.config import Settings

SCHEMA = Path(__file__).parent / "db" / "schema.sql"

DISTRIBUTORS = [("dist_1", "XYZ Central Distributors", "NCR-01")]

SALES_REPS = [
    ("rep_1", "Amit Sharma", "+919800000001", "dist_1"),
    ("rep_2", "Priya Verma", "+919800000002", "dist_1"),
]

BEATS = [
    ("beat_101", "North Market Route", "rep_1", "MONDAY"),
    ("beat_102", "South Bazaar Route", "rep_2", "TUESDAY"),
]

# id, name, beat_id, lat, lng, credit_limit, current_due
OUTLETS = [
    ("out_1", "City Corner General Store", "beat_101", 28.7975, 76.1322, 10000, 2000),
    ("out_2", "Gupta Kirana Store", "beat_101", 28.8010, 76.1360, 10000, 2000),
    ("out_3", "Shree Balaji Traders", "beat_101", 28.8055, 76.1295, 15000, 2000),
    ("out_4", "New Fresh Mart", "beat_102", 28.7890, 76.1400, 10000, 2000),
    ("out_5", "Sharma Provision Store", "beat_102", 28.7842, 76.1455, 8000, 2000),
]

# id, distributor_id, sku_code, name, unit_price, stock_qty
PRODUCTS = [
    ("prod_1", "dist_1", "SKU-TEA-500G", "Tea 500g", Decimal("250.00"), 200),
    ("prod_2", "dist_1", "SKU-BISC-100G", "Biscuits 100g", Decimal("20.00"), 1000),
    ("prod_3", "dist_1", "SKU-SOAP-125G", "Bath Soap 125g", Decimal("45.00"), 500),
    ("prod_4", "dist_1", "SKU-OIL-1L", "Sunflower Oil 1L", Decimal("160.00"), 100),
    ("prod_5", "dist_1", "SKU-ATTA-5KG", "Wheat Atta 5kg", Decimal("280.00"), 50),
]

TABLES = ("order_items", "orders", "visits", "products", "outlets",
          "beats", "sales_reps", "distributors")


def seed(database_url: str) -> None:
    with psycopg.connect(database_url) as conn:  # one transaction, commits on exit
        with conn.cursor() as cur:
            cur.execute(f"DROP TABLE IF EXISTS {', '.join(TABLES)} CASCADE")
            cur.execute(SCHEMA.read_text())
            cur.executemany("INSERT INTO distributors VALUES (%s,%s,%s)", DISTRIBUTORS)
            cur.executemany("INSERT INTO sales_reps VALUES (%s,%s,%s,%s)", SALES_REPS)
            cur.executemany("INSERT INTO beats VALUES (%s,%s,%s,%s)", BEATS)
            cur.executemany("INSERT INTO outlets VALUES (%s,%s,%s,%s,%s,%s,%s)", OUTLETS)
            cur.executemany("INSERT INTO products VALUES (%s,%s,%s,%s,%s,%s)", PRODUCTS)


if __name__ == "__main__":
    seed(Settings.from_env().database_url)
    print("Database seeded: 1 distributor, 2 reps, 2 beats, 5 outlets, 5 products.")
