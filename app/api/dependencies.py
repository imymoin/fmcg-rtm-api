from fastapi import Request

from app.services.beat_planner import BeatPlannerService


def beat_planner(request: Request) -> BeatPlannerService:
    return request.app.state.beat_planner
