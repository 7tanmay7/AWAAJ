from __future__ import annotations

from fastapi import APIRouter, status

from app.api.deps import ConvServiceDep, CurrentUserId, DBSession
from app.models.conversation import AgentTrace, Message
from app.schemas.agent import (
    AgentStepLog,
    CitationItem,
    StructuredAccessibleResponse,
    ToolCallRecord,
)
from app.schemas.conversation import (
    AgentTraceResponse,
    ChatTurnRequest,
    ChatTurnResponse,
    ConversationCreate,
    ConversationDetailResponse,
    ConversationResponse,
    MessageResponse,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _to_message_response(m: Message) -> MessageResponse:
    structured = (
        StructuredAccessibleResponse.model_validate(m.structured_response)
        if m.structured_response
        else None
    )
    citations = [CitationItem.model_validate(c) for c in (m.citations_json or [])]
    return MessageResponse(
        id=m.id,
        conversation_id=m.conversation_id,
        role=m.role,
        input_mode=m.input_mode,
        raw_content=m.raw_content,
        transcript_confidence=m.transcript_confidence,
        detected_language=m.detected_language,
        structured_response=structured,
        citations=citations,
        grounding_status=m.grounding_status,
        trace_id=m.trace_id,
        created_at=m.created_at,
    )


def _to_trace_response(t: AgentTrace) -> AgentTraceResponse:
    return AgentTraceResponse(
        trace_id=t.trace_id,
        conversation_id=t.conversation_id,
        document_id=t.document_id,
        steps=[AgentStepLog.model_validate(s) for s in (t.steps_json or [])],
        tool_calls=[ToolCallRecord.model_validate(tc) for tc in (t.tool_calls_json or [])],
        provider_name=t.provider_name,
        model_name=t.model_name,
        provider_mode=t.provider_mode,
        total_tokens=t.total_tokens,
        estimated_cost_usd=t.estimated_cost_usd,
        latency_ms=t.latency_ms,
        status=t.status,
        error_message=t.error_message,
        created_at=t.created_at,
    )


@router.get("", response_model=list[ConversationResponse])
async def list_conversations(
    user_id: CurrentUserId,
    session: DBSession,
    service: ConvServiceDep,
) -> list[ConversationResponse]:
    rows = await service.list_conversations(session, user_id)
    return [ConversationResponse.model_validate(r, from_attributes=True) for r in rows]


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreate,
    user_id: CurrentUserId,
    session: DBSession,
    service: ConvServiceDep,
) -> ConversationResponse:
    conv = await service.create_conversation(
        session,
        user_id=user_id,
        document_id=payload.document_id,
        title=payload.title,
        preferred_language=payload.preferred_language,
    )
    return ConversationResponse.model_validate(conv, from_attributes=True)


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation_detail(
    conversation_id: str,
    user_id: CurrentUserId,
    session: DBSession,
    service: ConvServiceDep,
) -> ConversationDetailResponse:
    conv = await service.get_conversation(session, user_id, conversation_id)
    msgs = await service.get_messages(session, user_id, conversation_id)
    trace = await service.get_latest_trace(session, user_id, conversation_id)
    return ConversationDetailResponse(
        conversation=ConversationResponse.model_validate(conv, from_attributes=True),
        messages=[_to_message_response(m) for m in msgs],
        latest_trace=_to_trace_response(trace) if trace else None,
    )


@router.post("/{conversation_id}/messages", response_model=ChatTurnResponse)
async def send_chat_message(
    conversation_id: str,
    payload: ChatTurnRequest,
    user_id: CurrentUserId,
    session: DBSession,
    service: ConvServiceDep,
) -> ChatTurnResponse:
    conv, user_msg, assistant_msg, trace = await service.process_turn(
        session,
        user_id=user_id,
        conversation_id=conversation_id,
        req=payload,
    )
    return ChatTurnResponse(
        conversation=ConversationResponse.model_validate(conv, from_attributes=True),
        user_message=_to_message_response(user_msg),
        assistant_message=_to_message_response(assistant_msg),
        trace=_to_trace_response(trace),
    )
