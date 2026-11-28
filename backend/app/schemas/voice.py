from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class LanguageDetectionRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


class LanguageDetectionResponse(BaseModel):
    language: Literal["en", "hi", "hinglish"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    script_profile: dict[str, float]


class UncertainSpan(BaseModel):
    text: str
    kind: Literal["number", "date", "dosage", "name"]
    reason: str


class STTResponse(BaseModel):
    transcript: str
    raw_transcript: str | None = None
    filler_words_removed: list[str] = Field(default_factory=list)
    language: Literal["en", "hi", "hinglish"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    needs_confirmation: bool
    confirmation_reason: str | None = None
    uncertain_spans: list[UncertainSpan] = Field(default_factory=list)
    provider: str
    provider_mode: Literal["live", "fallback_labelled"]
    warning: str | None = None


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=3000)
    language: Literal["en", "hi", "hinglish"] = "en"
    speaking_rate: float = Field(default=0.95, ge=0.6, le=1.4)


class TTSResponse(BaseModel):
    audio_base64: str | None = None
    mime_type: str = "audio/wav"
    provider: str
    provider_mode: Literal["live", "fallback_labelled"]
    use_browser_speech_fallback: bool = True
    warning: str | None = None
