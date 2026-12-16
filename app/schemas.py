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


class OrderItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku_code: str = Field(min_length=1)
    qty: int = Field(gt=0, le=100_000, strict=True)


class OrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sales_rep_id: str = Field(min_length=1)
    outlet_id: str = Field(min_length=1)
    items: list[OrderItemIn] = Field(min_length=1, max_length=100)


class OrderItemOut(BaseModel):
    sku_code: str
    qty: int
    unit_price: float


class OrderResponse(BaseModel):
    id: str
    outlet_id: str
    sales_rep_id: str
    status: str
    total_amount: float
    created_at: dt.datetime
    items: list[OrderItemOut]


class ParseNoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field(min_length=1, max_length=2000)


class ParsedItem(BaseModel):
    sku_code: str
    qty: int


class ParsedNoteResponse(BaseModel):
    items: list[ParsedItem]
    unmatched: list[str]
