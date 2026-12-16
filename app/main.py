from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.config import Settings
from app.db import Database
from app.errors import DomainError
from app.domain.geo import GeofenceValidator
from app.services.beat_planner import BeatPlannerService
from app.services.clock import BusinessClock
from app.services.llm_client import OpenAICompatibleClient
from app.services.note_parser import NoteParserService
from app.services.order_service import OrderService
from app.services.visit_service import VisitService


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": code, "message": message})


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    database = Database(settings.database_url)
    clock = BusinessClock(settings.timezone)

    app = FastAPI(title="FMCG Route-to-Market API")
    app.state.beat_planner = BeatPlannerService(database, clock)
    app.state.visit_service = VisitService(database, clock, GeofenceValidator(500.0))
    app.state.order_service = OrderService(database, clock)
    llm = OpenAICompatibleClient(
        settings.llm_api_key, settings.llm_base_url, settings.llm_model)
    app.state.note_parser = NoteParserService(database, llm)
    app.include_router(router)

    @app.exception_handler(DomainError)
    def on_domain_error(_: Request, exc: DomainError):
        return error_response(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    def on_validation_error(_: Request, exc: RequestValidationError):
        message = "; ".join(
            f"{'.'.join(str(p) for p in e['loc'][1:]) or 'body'}: {e['msg']}"
            for e in exc.errors())
        return error_response(400, "VALIDATION_ERROR", message)

    return app


app = create_app()
