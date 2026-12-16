from fastapi import Request

from app.services.beat_planner import BeatPlannerService
from app.services.note_parser import NoteParserService
from app.services.order_service import OrderService
from app.services.visit_service import VisitService


def beat_planner(request: Request) -> BeatPlannerService:
    return request.app.state.beat_planner


def visit_service(request: Request) -> VisitService:
    return request.app.state.visit_service


def order_service(request: Request) -> OrderService:
    return request.app.state.order_service


def note_parser(request: Request) -> NoteParserService:
    return request.app.state.note_parser
