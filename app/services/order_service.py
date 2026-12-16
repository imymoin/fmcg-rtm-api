from decimal import Decimal
from uuid import uuid4

from app.db import Database
from app.domain.models import OrderLine, Product
from app.errors import DomainError
from app.repositories.orders import OrderRepository
from app.repositories.outlets import OutletRepository
from app.repositories.products import ProductRepository
from app.repositories.visits import VisitRepository
from app.schemas import OrderItemOut, OrderRequest, OrderResponse
from app.services.access import load_rep_and_outlet
from app.services.clock import BusinessClock


class OrderService:
    def __init__(self, database: Database, clock: BusinessClock) -> None:
        self._db = database
        self._clock = clock

    def place_order(self, request: OrderRequest) -> OrderResponse:
        quantities = self._merge_quantities(request)

        # One explicit transaction: any exception rolls everything back.
        with self._db.connection() as conn, conn.transaction():
            # Locking the outlet serialises concurrent orders against its credit.
            rep, outlet = load_rep_and_outlet(
                conn, request.sales_rep_id, request.outlet_id, lock_outlet=True)

            now = self._clock.now()
            start, end = self._clock.day_bounds(now.date())
            if not VisitRepository(conn).visited_outlet_ids(rep.id, [outlet.id], start, end):
                raise DomainError(
                    "CHECK_IN_REQUIRED",
                    f"Check in at outlet '{outlet.id}' today before placing an order.")

            products_repo = ProductRepository(conn)
            products = products_repo.lock_by_sku(outlet.distributor_id, list(quantities))
            self._check_stock(quantities, products)

            lines = [OrderLine(sku, qty, products[sku].unit_price)
                     for sku, qty in quantities.items()]
            total = sum((l.qty * l.unit_price for l in lines), Decimal("0"))
            if total + outlet.current_due > outlet.credit_limit:
                raise DomainError(
                    "CREDIT_LIMIT_EXCEEDED",
                    f"Order total ({total:.2f}) plus current due ({outlet.current_due:.2f}) "
                    f"exceeds outlet credit limit ({outlet.credit_limit:.2f}).")

            order_id = f"ord_{uuid4().hex}"
            OrderRepository(conn).add(
                order_id, outlet.id, rep.id, "CONFIRMED", total, now, lines)
            products_repo.deduct_stock(quantities)
            OutletRepository(conn).add_due(outlet.id, total)

        return OrderResponse(
            id=order_id, outlet_id=outlet.id, sales_rep_id=rep.id, status="CONFIRMED",
            total_amount=float(total), created_at=now,
            items=[OrderItemOut(sku_code=l.sku_code, qty=l.qty,
                                unit_price=float(l.unit_price)) for l in lines])

    @staticmethod
    def _merge_quantities(request: OrderRequest) -> dict[str, int]:
        """Repeated SKUs are summed so stock is checked against the real total."""
        merged: dict[str, int] = {}
        for item in request.items:
            merged[item.sku_code] = merged.get(item.sku_code, 0) + item.qty
        return merged

    @staticmethod
    def _check_stock(quantities: dict[str, int], products: dict[str, Product]) -> None:
        unknown = [sku for sku in quantities if sku not in products]
        if unknown:
            raise DomainError("UNKNOWN_SKU", f"Unknown SKU(s): {', '.join(unknown)}.")
        short = [f"{sku} (requested {qty}, available {products[sku].stock_qty})"
                 for sku, qty in quantities.items() if qty > products[sku].stock_qty]
        if short:
            raise DomainError("INSUFFICIENT_STOCK", f"Insufficient stock: {'; '.join(short)}.")
