from uuid import uuid4

from app.db import Database
from app.domain.geo import Coordinate, GeofenceValidator
from app.errors import DomainError
from app.repositories.visits import VisitRepository
from app.schemas import CheckInRequest, VisitResponse
from app.services.access import load_rep_and_outlet
from app.services.clock import BusinessClock


class VisitService:
    def __init__(self, database: Database, clock: BusinessClock,
                 geofence: GeofenceValidator) -> None:
        self._db = database
        self._clock = clock
        self._geofence = geofence

    def check_in(self, request: CheckInRequest) -> VisitResponse:
        with self._db.connection() as conn:
            _, outlet = load_rep_and_outlet(conn, request.sales_rep_id, request.outlet_id)

            distance = self._geofence.distance(Coordinate(request.lat, request.lng), outlet)
            if not self._geofence.is_within(distance):
                raise DomainError(
                    "OUT_OF_GEOFENCE",
                    f"You are {distance:.1f} m from the outlet; check-in is allowed "
                    f"within {self._geofence.radius_meters:.0f} m.")

            visit = VisitResponse(
                id=f"visit_{uuid4().hex}",
                distance_meters=round(distance, 1),
                checked_in_at=self._clock.now(),
                **request.model_dump())
            VisitRepository(conn).add(
                visit.id, visit.sales_rep_id, visit.outlet_id, visit.lat, visit.lng,
                distance, visit.checked_in_at)
        return visit
