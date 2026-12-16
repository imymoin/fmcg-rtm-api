from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class SalesRep:
    id: str
    distributor_id: str


@dataclass(frozen=True)
class Beat:
    id: str
    name: str


@dataclass(frozen=True)
class Outlet:
    id: str
    name: str
    lat: float
    lng: float
    credit_limit: Decimal
    current_due: Decimal
    distributor_id: str


@dataclass(frozen=True)
class Product:
    sku_code: str
    name: str
    unit_price: Decimal
    stock_qty: int


@dataclass(frozen=True)
class OrderLine:
    sku_code: str
    qty: int
    unit_price: Decimal
