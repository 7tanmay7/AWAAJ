from __future__ import annotations

from typing import Any, TypedDict

from app.schemas.agent import AgentStepLog, ClarificationPayload, StructuredAccessibleResponse


class AgentState(TypedDict):
    trace_id: str
    user_id: str
    conversation_id: str
    document_id: str | None
    user_message: str
    input_mode: str
    transcript_confidence: float | None
    transcript_confirmed: bool
    preferred_language: str
    detected_language: str
    intent: str

    document_status: str
    document_title: str | None
    document_page_count: int
    conversation_history: list[dict[str, str]]

    retrieved_chunks: list[dict[str, Any]]
    inspected_pages: list[dict[str, Any]]
    verified_knowledge: list[dict[str, Any]]
    conflict_note: str | None
    evidence_sufficient: bool

    clarification_needed: bool
    clarification_payload: ClarificationPayload | None
    candidate_response: StructuredAccessibleResponse | None
    final_response: StructuredAccessibleResponse | None

    steps: list[AgentStepLog]
    iterations: int
    max_iterations: int
    token_budget: int
    tokens_used: int
    estimated_cost_usd: float
    provider_name: str
    model_name: str
    provider_mode: str
    should_terminate: bool
    error: str | None
