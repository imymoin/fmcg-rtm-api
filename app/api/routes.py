"""Thin controllers: parse input, call a service, return its result."""
import datetime as dt

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import beat_planner
from app.domain.geo import Coordinate
from app.errors import DomainError
from app.schemas import BeatPlanResponse
from app.services.beat_planner import BeatPlannerService

router = APIRouter(prefix="/api/v1")


@router.get("/reps/{rep_id}/beat-plan", response_model=BeatPlanResponse)
def get_beat_plan(
    rep_id: str,
    date: dt.date,
    lat: float | None = Query(None, ge=-90, le=90),
    lng: float | None = Query(None, ge=-180, le=180),
    service: BeatPlannerService = Depends(beat_planner),
):
    if (lat is None) != (lng is None):
        raise DomainError("VALIDATION_ERROR", "Provide both lat and lng, or neither.")
    origin = Coordinate(lat, lng) if lat is not None else None
    return service.get_plan(rep_id, date, origin)
