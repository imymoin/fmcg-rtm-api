"""Thin controllers: parse input, call a service, return its result."""
import datetime as dt

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import beat_planner, note_parser, order_service, visit_service
from app.domain.geo import Coordinate
from app.errors import DomainError
from app.schemas import (
    BeatPlanResponse,
    CheckInRequest,
    OrderRequest,
    OrderResponse,
    ParsedNoteResponse,
    ParseNoteRequest,
    VisitResponse,
)
from app.services.beat_planner import BeatPlannerService
from app.services.note_parser import NoteParserService
from app.services.order_service import OrderService
from app.services.visit_service import VisitService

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


@router.post("/visits/check-in", status_code=201, response_model=VisitResponse)
def check_in(body: CheckInRequest, service: VisitService = Depends(visit_service)):
    return service.check_in(body)


@router.post("/orders", status_code=201, response_model=OrderResponse)
def create_order(body: OrderRequest, service: OrderService = Depends(order_service)):
    return service.place_order(body)


@router.post("/orders/parse-note", response_model=ParsedNoteResponse)
def parse_note(body: ParseNoteRequest, service: NoteParserService = Depends(note_parser)):
    return service.parse(body.note)
