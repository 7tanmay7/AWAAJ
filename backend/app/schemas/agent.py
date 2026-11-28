from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class CitationItem(BaseModel):
    citation_id: str
    source_type: Literal["document", "verified_knowledge"]
    document_id: str | None = None
    document_title: str
    page_number: int | None = None
    section_title: str = "General"
    chunk_id: str | None = None
    excerpt: str = Field(..., max_length=600)
    relevance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    verified_in_retrieval: bool = True


class ActionStep(BaseModel):
    step_number: int = Field(..., ge=1)
    instruction: str = Field(..., min_length=1)
    emphasis: Literal["normal", "important", "warning"] = "normal"


class ClarificationPayload(BaseModel):
    needed: bool = False
    question: str = ""
    reason: str = ""
    suggested_options: list[str] = Field(default_factory=list)


class StructuredAccessibleResponse(BaseModel):
    response_type: Literal["explanation", "clarification", "insufficient_evidence"]
    language: Literal["en", "hi", "hinglish"]
    summary: str = Field(..., min_length=1)
    simple_points: list[str] = Field(default_factory=list)
    action_steps: list[ActionStep] = Field(default_factory=list)
    spoken_text: str = Field(..., min_length=1)
    uncertainty_note: str | None = None
    safety_disclaimer: str
    citations: list[CitationItem] = Field(default_factory=list)
    clarification: ClarificationPayload | None = None
    grounding_verified: bool = False
    grounding_issues: list[str] = Field(default_factory=list)
    provider_mode: Literal["live", "fallback_extractive"] = "fallback_extractive"


class ToolCallRecord(BaseModel):
    tool_name: str
    arguments: dict[str, Any]
    status: Literal["success", "error", "deduplicated", "blocked"]
    latency_ms: float
    summary: str


class AgentStepLog(BaseModel):
    step: str
    detail: str
    timestamp_ms: float
