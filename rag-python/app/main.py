"""FastAPI application factory for WorkMesh Enterprise Knowledge & Context Platform.

Consolidates API Gateway orchestration, permission-filtered retrieval, and grounded RAG synthesis.
"""

import contextvars
import json
import logging
import sys
import time
import uuid
from datetime import datetime, timezone
from http import HTTPStatus
from typing import Dict, Optional

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import health, internal_rag, metrics, public_v1
from app.api.concurrency import ConcurrencyLimitExceededError
from app.api.metrics import record_request_metric
from app.auth.user_context import AccessDeniedError, AuthenticationRequiredError
from app.common.config import DEFAULT_DEV_JWT_SECRET, Settings, get_settings
from app.contracts.errors import ErrorDetail, ErrorResponse
from app.indexing.repository import DatabaseUnavailableError
from app.rag.llm import DailyCapExceededError
from app.security.masking import SecretRedactingLogFilter

_request_id_ctx: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "workmesh_request_id", default=None
)

_HTTP_STATUS_ERROR_CODES: Dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "TOO_MANY_REQUESTS",
    500: "INTERNAL_ERROR",
    503: "SERVICE_UNAVAILABLE",
}


class JsonLogFormatter(logging.Formatter):
    """Serialize log records as valid single-line JSON with request correlation ID."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, object] = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = _request_id_ctx.get()
        if request_id:
            payload["request_id"] = request_id
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging(level: str) -> None:
    """Emit one JSON object per log line for unified observability with secret redaction."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())
    handler.addFilter(SecretRedactingLogFilter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
    # Prevent httpx from logging full request URLs containing API keys (?key=...)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def _status_to_error_code(status_code: int) -> str:
    if status_code in _HTTP_STATUS_ERROR_CODES:
        return _HTTP_STATUS_ERROR_CODES[status_code]
    try:
        return HTTPStatus(status_code).name
    except ValueError:
        return "HTTP_ERROR"


def _get_request_id(request: Request) -> str:
    return (
        getattr(request.state, "request_id", None)
        or getattr(request.state, "trace_id", None)
        or uuid.uuid4().hex
    )


def _build_api_error(
    status_code: int,
    code: str,
    message: str,
    request_id: str,
    headers: Optional[Dict[str, str]] = None,
) -> JSONResponse:
    """Build uniform ErrorResponse payload matching {"error": {"code", "message", "request_id"}}."""
    body = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            request_id=request_id,
        )
    )
    return JSONResponse(
        status_code=status_code,
        headers=headers,
        content=body.model_dump(),
    )


TAGS_METADATA = [
    {
        "name": "public_v1",
        "description": "Public enterprise search, grounded Q&A, and administrative management endpoints.",
    },
    {
        "name": "health",
        "description": "Liveness (/health) and readiness (/ready) probes for container orchestration.",
    },
    {
        "name": "metrics",
        "description": "Prometheus-compatible operational metrics and request latency summaries.",
    },
    {
        "name": "internal",
        "description": "Internal contract endpoints for multi-source knowledge retrieval.",
    },
]


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    if settings is None:
        settings = get_settings()
    configure_logging(settings.log_level)

    if settings.is_dev:
        logging.getLogger(__name__).warning(
            "SECURITY WARNING: AUTH_MODE is set to 'dev'. Header-based identity spoofing is enabled. Dev mode is NOT safe for production!"
        )
        if settings.jwt_secret == DEFAULT_DEV_JWT_SECRET:
            logging.getLogger(__name__).warning(
                "SECURITY WARNING: Using default JWT secret in dev mode. Set a strong JWT_SECRET before deploying to production."
            )

    application = FastAPI(
        title="WorkMesh Platform API",
        version="1.0.0",
        summary="Permission-aware enterprise knowledge search and grounded Q&A API.",
        description=(
            "Unified Enterprise Knowledge & Context Platform API with pushdown ACL "
            "filtering, hybrid lexical + pgvector retrieval, and grounded citations."
        ),
        openapi_tags=TAGS_METADATA,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # -----------------------------------------------------------------------
    # CORS Configuration
    # -----------------------------------------------------------------------
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-Id", "X-Trace-Id"],
    )

    # -----------------------------------------------------------------------
    # Middleware: Request ID correlation, structured access logging & metrics
    # -----------------------------------------------------------------------
    @application.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = (
            request.headers.get("X-Request-Id")
            or request.headers.get("X-Trace-Id")
            or uuid.uuid4().hex
        )
        request.state.request_id = request_id
        request.state.trace_id = request_id
        token = _request_id_ctx.set(request_id)
        start_time = time.perf_counter()
        try:
            response = await call_next(request)
            duration = time.perf_counter() - start_time
            response.headers["X-Request-Id"] = request_id
            logging.getLogger("workmesh.http").info(
                "http_request method=%s path=%s status=%d duration_ms=%.2f",
                request.method,
                request.url.path,
                response.status_code,
                duration * 1000.0,
            )
            record_request_metric(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_seconds=duration,
            )
            return response
        finally:
            _request_id_ctx.reset(token)

    # -----------------------------------------------------------------------
    # Routers
    # -----------------------------------------------------------------------
    application.include_router(health.router)
    application.include_router(public_v1.router)
    application.include_router(internal_rag.router)
    application.include_router(metrics.router)

    # -----------------------------------------------------------------------
    # Exception Handlers (Uniform ErrorResponse: {"error": {"code", "message", "request_id"}})
    # -----------------------------------------------------------------------
    @application.exception_handler(AuthenticationRequiredError)
    async def authentication_required_handler(
        request: Request, exc: AuthenticationRequiredError
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        logging.getLogger(__name__).warning(
            "authentication_required path=%s msg=%s request_id=%s",
            request.url.path,
            exc.message,
            request_id,
        )
        return _build_api_error(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            message=exc.message,
            request_id=request_id,
        )

    @application.exception_handler(ConcurrencyLimitExceededError)
    async def concurrency_limit_handler(
        request: Request, exc: ConcurrencyLimitExceededError
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        logging.getLogger(__name__).warning(
            "concurrency_limit_exceeded path=%s retry_after=%d request_id=%s",
            request.url.path,
            exc.retry_after,
            request_id,
        )
        return _build_api_error(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="SERVICE_UNAVAILABLE",
            message=exc.message,
            request_id=request_id,
            headers={"Retry-After": str(exc.retry_after)},
        )

    @application.exception_handler(DailyCapExceededError)
    async def daily_cap_handler(
        request: Request, exc: DailyCapExceededError
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        logging.getLogger(__name__).warning(
            "gemini_daily_cap_exceeded path=%s request_id=%s",
            request.url.path,
            request_id,
        )
        return _build_api_error(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="TOO_MANY_REQUESTS",
            message=exc.message,
            request_id=request_id,
        )

    @application.exception_handler(AccessDeniedError)
    async def access_denied_handler(
        request: Request, exc: AccessDeniedError
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        logging.getLogger(__name__).warning(
            "access_denied path=%s msg=%s request_id=%s",
            request.url.path,
            exc.message,
            request_id,
        )
        return _build_api_error(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message=exc.message,
            request_id=request_id,
        )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        errors = exc.errors()
        if errors:
            first_err = errors[0]
            loc = ".".join(str(loc_item) for loc_item in first_err.get("loc", []) if loc_item != "body")
            msg = first_err.get("msg", "request validation failed")
            detail = f"{loc} {msg}".strip() if loc else msg
        else:
            detail = "request validation failed"

        status_code = (
            status.HTTP_400_BAD_REQUEST
            if request.url.path.startswith("/api/v1")
            else status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        code = "BAD_REQUEST" if status_code == status.HTTP_400_BAD_REQUEST else "VALIDATION_ERROR"

        logging.getLogger(__name__).info(
            "validation_failed path=%s detail='%s' request_id=%s status=%s",
            request.url.path,
            detail,
            request_id,
            status_code,
        )
        return _build_api_error(
            status_code=status_code,
            code=code,
            message=detail,
            request_id=request_id,
        )

    @application.exception_handler(DatabaseUnavailableError)
    async def database_unavailable(
        request: Request, exc: DatabaseUnavailableError
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        logging.getLogger(__name__).error(
            "database_unavailable path=%s err=%s request_id=%s",
            request.url.path,
            str(exc),
            request_id,
        )
        return _build_api_error(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="SERVICE_UNAVAILABLE",
            message="database service is unavailable",
            request_id=request_id,
        )

    @application.exception_handler(HTTPException)
    async def http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        return _build_api_error(
            status_code=exc.status_code,
            code=_status_to_error_code(exc.status_code),
            message=str(exc.detail),
            request_id=request_id,
            headers=dict(exc.headers) if exc.headers else None,
        )

    @application.exception_handler(Exception)
    async def unhandled_exception(
        request: Request, exc: Exception
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        logging.getLogger(__name__).exception(
            "unhandled_exception path=%s request_id=%s",
            request.url.path,
            request_id,
        )
        return _build_api_error(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_ERROR",
            message="unexpected server error",
            request_id=request_id,
        )

    return application


app = create_app()
