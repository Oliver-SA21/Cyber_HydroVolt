"""Uniform HTTP error responses (``codigos_error.md``)."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class APIError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []


def _request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    return str(value or uuid.uuid4())


def _body(code: str, message: str, details: list[dict[str, Any]], request_id: str) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": request_id,
        }
    }


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(APIError)
    async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_body(exc.code, exc.message, exc.details, _request_id(request)),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            {
                "field": ".".join(str(part) for part in error.get("loc", []) if part != "body"),
                "issue": error.get("msg", "Valor inválido."),
            }
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=_body(
                "VALIDATION_ERROR",
                "La solicitud no es válida.",
                details,
                _request_id(request),
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        codes = {
            400: "BAD_REQUEST",
            401: "UNAUTHENTICATED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "BAD_REQUEST",
            409: "CONFLICT",
            422: "VALIDATION_ERROR",
            429: "RATE_LIMITED",
            503: "SERVICE_UNAVAILABLE",
        }
        detail = exc.detail if isinstance(exc.detail, str) else "Error de la solicitud."
        return JSONResponse(
            status_code=exc.status_code,
            content=_body(
                codes.get(exc.status_code, "INTERNAL_ERROR"),
                detail,
                [],
                _request_id(request),
            ),
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning("Integrity error on %s: %s", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=409,
            content=_body(
                "CONFLICT",
                "La operación entra en conflicto con datos existentes.",
                [],
                _request_id(request),
            ),
        )

    @app.exception_handler(OperationalError)
    async def operational_error_handler(request: Request, exc: OperationalError) -> JSONResponse:
        logger.error("Database unavailable on %s: %s", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content=_body(
                "SERVICE_UNAVAILABLE",
                "La base de datos no está disponible.",
                [],
                _request_id(request),
            ),
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.exception("Database error on %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content=_body(
                "INTERNAL_ERROR",
                "Error interno del servidor.",
                [],
                _request_id(request),
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        # Never expose stack traces or SQL. The request_id allows log correlation.
        logger.exception("Unhandled error on %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content=_body(
                "INTERNAL_ERROR",
                "Error interno del servidor.",
                [],
                _request_id(request),
            ),
        )
