"""FastAPI application factory for the Cyber-HydroVolt prototype."""

from __future__ import annotations

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (register ORM metadata)
from .config import Settings
from .database import Base, build_engine, build_session_factory
from .errors import install_error_handlers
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
from .services.simulation import SimulationRunner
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
            Base.metadata.create_all(engine)
        seed_initial_data(factory, settings)
        app.state.ws_manager = ConnectionManager()
        app.state.simulation_runner = SimulationRunner()
        publisher: asyncio.Task | None = None
        if settings.outbox_publisher_enabled:
            publisher = asyncio.create_task(publisher_loop(app), name="chv-outbox")
        try:
            yield
        finally:
            if publisher is not None:
                publisher.cancel()
                with suppress(asyncio.CancelledError):
                    await publisher
            await app.state.simulation_runner.stop()
            engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "Prototipo académico con datos simulados. No controla infraestructura real. "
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

    return app


app = create_app()
