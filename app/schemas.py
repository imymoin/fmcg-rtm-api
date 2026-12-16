"""HTTP request and response contracts."""
import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class CheckInRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sales_rep_id: str = Field(min_length=1)
    outlet_id: str = Field(min_length=1)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class VisitResponse(BaseModel):
    id: str
    sales_rep_id: str
    outlet_id: str
    lat: float
    lng: float
    distance_meters: float
    checked_in_at: dt.datetime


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
