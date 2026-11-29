from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class PasteDocumentRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    text: str = Field(..., min_length=10, max_length=50000)
    language_hint: Literal["auto", "en", "hi", "hinglish"] = "auto"


class ReprocessRequest(BaseModel):
    force_ocr: bool = False
    resume_from_checkpoint: bool = True


class DocumentPageResponse(BaseModel):
    page_number: int
    cleaned_text: str
    ocr_confidence: float | None = None
    extraction_method: str


class DocumentResponse(BaseModel):
    id: str
    user_id: str
    title: str
    original_filename: str
    mime_type: str
    source_type: str
    file_size_bytes: int
    sha256_hash: str
    status: Literal["pending", "processing", "completed", "failed"]
    ocr_used: bool
    ocr_engine: str | None = None
    detected_languages: list[str] = Field(default_factory=list)
    page_count: int
    chunk_count: int
    error_message: str | None = None
    processing_warnings: list[str] = Field(default_factory=list)
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    duplicate_detected: bool = False
    message: str
