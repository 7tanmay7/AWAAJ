from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.agent import (
    AgentStepLog,
    CitationItem,
    StructuredAccessibleResponse,
    ToolCallRecord,
)


class ConversationCreate(BaseModel):
    document_id: str | None = None
    title: str = Field(default="Understand Session", min_length=1, max_length=200)
    preferred_language: Literal["en", "hi", "hinglish"] = "en"


class ConversationResponse(BaseModel):
    id: str
    user_id: str
    document_id: str | None = None
    module: str
    title: str
    preferred_language: str
    created_at: datetime
    updated_at: datetime


class ChatTurnRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    document_id: str | None = None
    preferred_language: Literal["auto", "en", "hi", "hinglish"] = "auto"
    input_mode: Literal["text", "voice"] = "text"
    transcript_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    transcript_confirmed: bool = True


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    input_mode: str
    raw_content: str
    transcript_confidence: float | None = None
    detected_language: str | None = None
    structured_response: StructuredAccessibleResponse | None = None
    citations: list[CitationItem] = Field(default_factory=list)
    grounding_status: str | None = None
    trace_id: str | None = None
    created_at: datetime


class AgentTraceResponse(BaseModel):
    trace_id: str
    conversation_id: str
    document_id: str | None = None
    steps: list[AgentStepLog] = Field(default_factory=list)
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    provider_name: str
    model_name: str
    provider_mode: str
    total_tokens: int
    estimated_cost_usd: float
    latency_ms: float
    status: str
    error_message: str | None = None
    created_at: datetime


class ChatTurnResponse(BaseModel):
    conversation: ConversationResponse
    user_message: MessageResponse
    assistant_message: MessageResponse
    trace: AgentTraceResponse


class ConversationDetailResponse(BaseModel):
    conversation: ConversationResponse
    messages: list[MessageResponse]
    latest_trace: AgentTraceResponse | None = None
