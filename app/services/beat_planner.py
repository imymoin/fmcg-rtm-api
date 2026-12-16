from datetime import date

from app.db import Database
from app.domain.geo import Coordinate, OutletDistanceSorter
from app.errors import DomainError
from app.repositories.outlets import BeatRepository, OutletRepository
from app.repositories.reps import SalesRepRepository
from app.repositories.visits import VisitRepository
from app.schemas import BeatOut, BeatPlanResponse, OutletOut
from app.services.clock import BusinessClock

DAYS = ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY")


class BeatPlannerService:
    def __init__(self, database: Database, clock: BusinessClock) -> None:
        self._db = database
        self._clock = clock

    def get_plan(self, rep_id: str, day: date,
                 origin: Coordinate | None) -> BeatPlanResponse:
        day_name = DAYS[day.weekday()]
        with self._db.connection() as conn:
            if SalesRepRepository(conn).get(rep_id) is None:
                raise DomainError.not_found("REP_NOT_FOUND", f"Sales rep '{rep_id}' does not exist.")

            beat = BeatRepository(conn).find_for_day(rep_id, day_name)
            if beat is None:
                return BeatPlanResponse(date=day, day_of_week=day_name, beat=None)

            outlets = OutletRepository(conn).list_by_beat(beat.id)
            start, end = self._clock.day_bounds(day)
            visited = VisitRepository(conn).visited_outlet_ids(
                rep_id, [o.id for o in outlets], start, end)

        ordered = (OutletDistanceSorter.nearest_first(origin, outlets)
                   if origin else [(o, None) for o in outlets])

        return BeatPlanResponse(
            date=day,
            day_of_week=day_name,
            beat=BeatOut(id=beat.id, name=beat.name, outlets=[
                OutletOut(
                    id=o.id, name=o.name, lat=o.lat, lng=o.lng,
                    distance_from_rep_meters=None if d is None else round(d, 1),
                    credit_limit=float(o.credit_limit),
                    current_due=float(o.current_due),
                    visited_today=o.id in visited,
                ) for o, d in ordered
            ]),
        )
