from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RetrieveDocumentContextInput(BaseModel):
    document_id: str | None = Field(default=None, description="Active document UUID owned by current user.")
    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=10)


class InspectDocumentPageInput(BaseModel):
    document_id: str = Field(..., min_length=1, max_length=64)
    page_number: int = Field(..., ge=1, le=500)


class SearchVerifiedKnowledgeInput(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    top_k: int = Field(default=3, ge=1, le=5)


class RequestClarificationInput(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    reason: str = Field(..., min_length=3, max_length=300)
    suggested_options: list[str] = Field(default_factory=list, max_length=5)


class GenerateAccessibleResponseInput(BaseModel):
    response_type: Literal["explanation", "clarification", "insufficient_evidence"]
    language: Literal["en", "hi", "hinglish"]
    summary: str = Field(..., min_length=1, max_length=1200)
    simple_points: list[str] = Field(default_factory=list, max_length=10)
    action_steps: list[dict] = Field(default_factory=list, max_length=8)
    spoken_text: str = Field(..., min_length=1, max_length=2500)
    uncertainty_note: str | None = None
    citation_ids: list[str] = Field(default_factory=list)
