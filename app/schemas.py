"""HTTP request and response contracts."""
import datetime as dt

from pydantic import BaseModel


class OutletOut(BaseModel):
    id: str
    name: str
    lat: float
    lng: float
    distance_from_rep_meters: float | None
    credit_limit: float
    current_due: float
    visited_today: bool


class BeatOut(BaseModel):
    id: str
    name: str
    outlets: list[OutletOut]


class BeatPlanResponse(BaseModel):
    date: dt.date
    day_of_week: str
    beat: BeatOut | None
