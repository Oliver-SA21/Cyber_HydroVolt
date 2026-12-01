"""FastAPI application factory for the Cyber-HydroVolt prototype."""

from __future__ import annotations

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from . import models  # noqa: F401  (register ORM metadata)
from .config import Settings
from .database import Base, build_engine, build_session_factory
from .errors import install_error_handlers
from .mongodb import MongoDocumentStore
from .routers import (
    alerts,
    anomalies,
    auth,
    devices,
    events,
    reports,
    sensors,
    simulation,
    telemetry,
    users,
)
from .seed import seed_initial_data
from .services.outbox import publisher_loop
from .services.reports import recover_reports, report_worker_loop
from .services.simulation import SimulationRunner
from .services.telemetry import recover_spool, spool_worker_loop
from .services.telemetry_spool import TelemetrySpool
from .ws import ConnectionManager, websocket_endpoint

logger = logging.getLogger(__name__)

API_PREFIX = "/api/v1"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = build_engine(settings)
    factory = build_session_factory(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.auto_create_tables:
            logger.warning(
                "CHV_AUTO_CREATE_TABLES is enabled; Alembic is bypassed. "
                "Use it only for tests or throwaway databases."
            )
            Base.metadata.create_all(engine)
        seed_initial_data(factory, settings)
        # Interrupted operations are reconciled before accepting traffic.
        recover_reports(factory)
        app.state.ws_manager = ConnectionManager()
        app.state.simulation_runner = SimulationRunner()
        app.state.mongo_store = MongoDocumentStore(settings)
        # Telemetry spool: recover what an earlier run could not persist. A
        # failure here must never stop the API from starting.
        spool_worker: asyncio.Task | None = None
        if app.state.telemetry_spool is not None:
            app.state.telemetry_spool.startup_cleanup()
            try:
                await asyncio.to_thread(recover_spool, app)
            except Exception:
                logger.exception("Telemetry spool recovery at start-up failed")
        publisher: asyncio.Task | None = None
        report_worker: asyncio.Task | None = None
        if settings.outbox_publisher_enabled:
            publisher = asyncio.create_task(publisher_loop(app), name="chv-outbox")
        if settings.report_worker_enabled:
            report_worker = asyncio.create_task(report_worker_loop(app), name="chv-reports")
        if app.state.telemetry_spool is not None and settings.telemetry_spool_worker_enabled:
            spool_worker = asyncio.create_task(spool_worker_loop(app), name="chv-spool")
        try:
            yield
        finally:
            for task in (publisher, report_worker, spool_worker):
                if task is not None:
                    task.cancel()
                    with suppress(asyncio.CancelledError):
                        await task
            await app.state.simulation_runner.stop()
            await app.state.mongo_store.close()
            engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "Prototipo acadÃ©mico con datos simulados. No controla infraestructura real. "
            "Contrato de referencia: docs/08_api/openapi.yaml."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = factory
    app.state.ws_manager = ConnectionManager()
    app.state.simulation_runner = SimulationRunner()
    app.state.mongo_store = MongoDocumentStore(settings)
    # Created without touching the disk; the directory is made on first use.
    app.state.telemetry_spool = (
        TelemetrySpool.from_settings(settings) if settings.telemetry_spool_enabled else None
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request.state.request_id = uuid.uuid4()
        response = await call_next(request)
        response.headers["X-Request-ID"] = str(request.state.request_id)
        return response

    install_error_handlers(app)

    for module in (
        auth,
        users,
        devices,
        sensors,
        telemetry,
        events,
        anomalies,
        alerts,
        reports,
        simulation,
    ):
        app.include_router(module.router, prefix=API_PREFIX)

    app.add_api_websocket_route(f"{API_PREFIX}/ws", websocket_endpoint)

    def custom_openapi() -> dict:
        """Publish the JWT security schemes declared in ``docs/08_api/openapi.yaml``.

        FastAPI cannot infer them because authentication is resolved from the raw
        request (Bearer header or HttpOnly cookie), not through an OAuth2 dependency.
        This only documents the existing behaviour; it does not enforce anything new.
        """
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )
        schema.setdefault("components", {})["securitySchemes"] = {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
            },
            "jwtCookie": {
                "type": "apiKey",
                "in": "cookie",
                "name": settings.cookie_name,
                "description": (
                    "Cookie HttpOnly con el mismo JWT; alternativa a Bearer para "
                    "clientes de navegador"
                ),
            },
            "EmitterAuth": {
                "type": "apiKey",
                "in": "header",
                "name": "X-Emitter-Token",
                "description": (
                    "Credencial tÃ©cnica de un emisor de telemetrÃ­a en formato "
                    "`<code>.<secreto>`; sÃ³lo habilita `telemetry:write`."
                ),
            },
        }
        schema["security"] = [{"BearerAuth": []}, {"jwtCookie": []}]
        login = schema.get("paths", {}).get(f"{API_PREFIX}/auth/token", {}).get("post")
        if login is not None:
            login["security"] = []
        batch = (
            schema.get("paths", {})
            .get(f"{API_PREFIX}/telemetry/measurements:batch", {})
            .get("post")
        )
        if batch is not None:
            batch["security"] = [
                {"BearerAuth": []},
                {"jwtCookie": []},
                {"EmitterAuth": []},
            ]
        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi  # type: ignore[method-assign]

    return app


app = create_app()

