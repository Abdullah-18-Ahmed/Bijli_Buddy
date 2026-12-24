import asyncio
from contextlib import asynccontextmanager
import logging
import sqlite3
from time import perf_counter

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse

from agents.graph import compile_graph
from agents.provider import OpenAIProvider
from config import KARACHI, Settings, karachi_now, load_settings
import db
from postgres_store import PostgresStorageError
from routes import router
from schemas import ApiErrorDetail, ErrorResponse, FieldError
from services import reminders
from services.household import DomainError

logger = logging.getLogger(__name__)


def error_response(status, code, message, fields=()):
    error = ErrorResponse(error=ApiErrorDetail(code=code, message=message, fields=list(fields)))
    return JSONResponse(error.model_dump(), status_code=status)


def create_app(settings: Settings | None = None, *, clock=karachi_now, provider=None, start_scheduler=True):
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.hosted and not settings.database_url:
            raise RuntimeError("Set the server-side DATABASE_URL before deploying Bijli Buddy.")
        demo = db.load_demo(settings.data_dir)
        await run_in_threadpool(db.initialize, settings.database, demo)
        app.state.settings = settings
        app.state.demo = demo
        app.state.clock = clock
        app.state.provider = provider or OpenAIProvider(settings)
        app.state.graph = compile_graph(app.state.provider)
        app.state.image_gate = asyncio.Semaphore(1)

        def reconcile():
            reminders.tick(settings.database, clock())

        scheduler = None
        if start_scheduler and not settings.hosted:
            await run_in_threadpool(reconcile)
            scheduler = BackgroundScheduler(timezone=KARACHI)
            scheduler.add_job(reconcile, "interval", seconds=15, max_instances=1, coalesce=True)
            scheduler.start()
        try:
            yield
        finally:
            if scheduler is not None:
                await run_in_threadpool(scheduler.shutdown)

    application = FastAPI(title="Bijli Buddy AI", lifespan=lifespan)
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)

    @application.middleware("http")
    async def check_write_origin(request: Request, call_next):
        started = perf_counter()
        if request.method in {"PUT", "POST", "PATCH", "DELETE"}:
            origin = request.headers.get("origin")
            if (origin and origin not in settings.allowed_origins) or request.headers.get("sec-fetch-site") == "cross-site":
                return error_response(403, "invalid_origin", "Open Bijli Buddy from its configured app address.")
            media_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
            accepted = "multipart/form-data" if request.url.path == "/api/analyze-bill" else "application/json"
            if request.url.path.startswith("/api/") and media_type != accepted:
                return error_response(415, "unsupported_media", "Use the content type required by this operation.")
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "private, no-store"
        route = request.scope.get("route")
        logger.info("%s %s %s %.1fms", request.method, getattr(route, "path", "unmatched"),
                    response.status_code, (perf_counter() - started) * 1000)
        return response

    if settings.allow_direct_frontend:
        application.add_middleware(
            CORSMiddleware, allow_origins=[settings.frontend_origin],
            allow_methods=["GET", "PUT", "POST"],
            allow_headers=["content-type", "x-bijli-action", "if-match", "idempotency-key"],
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error(_request, error):
        fields = []
        for issue in error.errors():
            path = ".".join(str(part) for part in issue["loc"] if part not in {"body", "query", "path"})
            fields.append(FieldError(path=path, message=issue["msg"]))
        return error_response(422, "validation_error", "Check the highlighted fields.", fields)

    @application.exception_handler(DomainError)
    async def domain_error(_request, error):
        return error_response(error.status, error.code, error.message)

    @application.exception_handler(sqlite3.Error)
    @application.exception_handler(PostgresStorageError)
    async def storage_error(_request, _error):
        logger.warning("Household storage operation failed")
        return error_response(503, "storage_unavailable", "Saved data could not be accessed. Refresh and try again.")

    @application.exception_handler(Exception)
    async def unexpected_error(_request, _error):
        logger.error("Unexpected application failure")
        return error_response(500, "unexpected_error", "An unexpected error occurred. Please try again.")

    application.include_router(router)
    return application


app = create_app()
