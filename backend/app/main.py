from __future__ import annotations

from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AwaazError, awaaz_exception_handler, http_exception_handler
from app.core.logging import configure_logging, trace_id_var


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.awaaz_log_level)
    _ = settings.storage_path
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AWAAZ Accessibility Platform API",
        version="0.1.0",
        description="Voice-first, document-grounded multilingual accessibility platform (UNDERSTAND module).",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.awaaz_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def attach_trace_id(request: Request, call_next):
        tid = request.headers.get("X-Trace-Id") or f"req_{uuid4().hex[:12]}"
        trace_id_var.set(tid)
        response = await call_next(request)
        response.headers["X-Trace-Id"] = tid
        return response

    app.add_exception_handler(AwaazError, awaaz_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(HTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
