from __future__ import annotations

from typing import Any

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.core.logging import trace_id_var


class AwaazError(Exception):
    """Base domain exception for AWAAZ."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, detail: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail


class ValidationError(AwaazError):
    status_code = 422
    code = "VALIDATION_ERROR"


class NotFoundError(AwaazError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "NOT_FOUND"


class AuthorizationError(AwaazError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "FORBIDDEN"


class DocumentProcessingError(AwaazError):
    status_code = 422
    code = "DOCUMENT_PROCESSING_ERROR"


class ProviderUnavailableError(AwaazError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    code = "PROVIDER_UNAVAILABLE"


class ToolExecutionError(AwaazError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "TOOL_EXECUTION_ERROR"


class AgentBudgetExceededError(AwaazError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    code = "AGENT_BUDGET_EXCEEDED"


def error_envelope(code: str, message: str, detail: Any = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "detail": detail,
            "trace_id": trace_id_var.get(),
        }
    }


async def awaaz_exception_handler(_request: Request, exc: AwaazError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_envelope(exc.code, exc.message, exc.detail),
    )


async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_envelope("HTTP_ERROR", str(exc.detail)),
    )
