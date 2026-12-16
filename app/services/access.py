from app.db import Connection
from app.domain.models import Outlet, SalesRep
from app.errors import DomainError
from app.repositories.outlets import OutletRepository
from app.repositories.reps import SalesRepRepository


def load_rep_and_outlet(conn: Connection, rep_id: str, outlet_id: str,
                        *, lock_outlet: bool = False) -> tuple[SalesRep, Outlet]:
    """Shared by check-in and ordering: both must exist and share a distributor."""
    rep = SalesRepRepository(conn).get(rep_id)
    if rep is None:
        raise DomainError.not_found("REP_NOT_FOUND", f"Sales rep '{rep_id}' does not exist.")
    outlet = OutletRepository(conn).get(outlet_id, for_update=lock_outlet)
    if outlet is None:
        raise DomainError.not_found("OUTLET_NOT_FOUND", f"Outlet '{outlet_id}' does not exist.")
    if outlet.distributor_id != rep.distributor_id:
        raise DomainError("DISTRIBUTOR_MISMATCH", "Outlet belongs to a different distributor.")
    return rep, outlet
