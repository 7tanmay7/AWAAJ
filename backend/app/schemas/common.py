from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ProviderCapability(BaseModel):
    provider: str
    model: str | None = None
    mode: Literal["live", "local", "fallback_labelled"]
    supported_languages: list[str] = Field(default_factory=list)
    notes: str = ""


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    app: str
    database_dialect: str
    modules_enabled: list[str]
    modules_planned: list[str]
    providers: dict[str, ProviderCapability]
