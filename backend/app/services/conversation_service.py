from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import run_understand_agent
from app.core.config import Settings
from app.core.exceptions import AuthorizationError, NotFoundError
from app.core.logging import conversation_id_var, trace_id_var
from app.models.conversation import AgentTrace, Conversation, Message
from app.models.document import Document
from app.providers.llm import LLMProvider
from app.rag.retriever import HybridRetriever
from app.schemas.conversation import ChatTurnRequest
from app.services.document_service import ensure_user_exists
from app.voice.language import detect_language


class ConversationService:
    """Manages conversations, message persistence, agent execution, and trace logging."""

    def __init__(
        self,
        settings: Settings,
        retriever: HybridRetriever | None = None,
        llm_provider: LLMProvider | None = None,
    ) -> None:
        self.settings = settings
        self.retriever = retriever
        self.llm_provider = llm_provider

    async def create_conversation(
        self,
        session: AsyncSession,
        *,
        user_id: str,
        document_id: str | None = None,
        title: str = "Understand Session",
        preferred_language: str = "en",
    ) -> Conversation:
        await ensure_user_exists(session, user_id)
        if document_id is not None:
            doc = await session.get(Document, document_id)
            if doc is None:
                raise NotFoundError("Document not found.")
            if doc.user_id != user_id:
                raise AuthorizationError("Cannot bind conversation to another user's document.")

        conv = Conversation(
            user_id=user_id,
            document_id=document_id,
            module="understand",
            title=title[:200],
            preferred_language=preferred_language,
        )
        session.add(conv)
        await session.commit()
        await session.refresh(conv)
        return conv

    async def list_conversations(self, session: AsyncSession, user_id: str) -> list[Conversation]:
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
        )
        return list((await session.execute(stmt)).scalars().all())

    async def get_conversation(
        self, session: AsyncSession, user_id: str, conversation_id: str
    ) -> Conversation:
        conv = await session.get(Conversation, conversation_id)
        if conv is None:
            raise NotFoundError("Conversation not found.")
        if conv.user_id != user_id:
            raise AuthorizationError("Cross-user conversation access denied.")
        return conv

    async def get_messages(
        self, session: AsyncSession, user_id: str, conversation_id: str
    ) -> list[Message]:
        await self.get_conversation(session, user_id, conversation_id)
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id, Message.user_id == user_id)
            .order_by(Message.created_at.asc())
        )
        return list((await session.execute(stmt)).scalars().all())

    async def get_latest_trace(
        self, session: AsyncSession, user_id: str, conversation_id: str
    ) -> AgentTrace | None:
        stmt = (
            select(AgentTrace)
            .where(AgentTrace.conversation_id == conversation_id, AgentTrace.user_id == user_id)
            .order_by(AgentTrace.created_at.desc())
            .limit(1)
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    async def process_turn(
        self,
        session: AsyncSession,
        *,
        user_id: str,
        conversation_id: str,
        req: ChatTurnRequest,
    ) -> tuple[Conversation, Message, Message, AgentTrace]:
        conv = await self.get_conversation(session, user_id, conversation_id)
        active_doc_id = req.document_id if req.document_id is not None else conv.document_id
        if req.document_id is not None and req.document_id != conv.document_id:
            doc = await session.get(Document, req.document_id)
            if doc is None:
                raise NotFoundError("Document not found.")
            if doc.user_id != user_id:
                raise AuthorizationError("Cannot access another user's document.")
            conv.document_id = req.document_id

        trace_id = f"tr_{uuid4().hex[:16]}"
        trace_id_var.set(trace_id)
        conversation_id_var.set(conversation_id)

        existing_msgs = await self.get_messages(session, user_id, conversation_id)
        history = [{"role": m.role, "content": m.raw_content} for m in existing_msgs[-6:]]

        user_lang = (
            req.preferred_language
            if req.preferred_language != "auto"
            else detect_language(req.message).language
        )

        user_msg = Message(
            conversation_id=conversation_id,
            user_id=user_id,
            role="user",
            input_mode=req.input_mode,
            raw_content=req.message.strip(),
            transcript_confidence=req.transcript_confidence,
            detected_language=user_lang,
            trace_id=trace_id,
        )
        session.add(user_msg)
        await session.flush()

        agent_res = await run_understand_agent(
            session=session,
            settings=self.settings,
            trace_id=trace_id,
            user_id=user_id,
            conversation_id=conversation_id,
            document_id=active_doc_id,
            user_message=req.message.strip(),
            input_mode=req.input_mode,
            transcript_confidence=req.transcript_confidence,
            transcript_confirmed=req.transcript_confirmed,
            preferred_language=req.preferred_language,
            conversation_history=history,
            retriever=self.retriever,
            llm_provider=self.llm_provider,
        )

        structured = agent_res.response
        assistant_msg = Message(
            conversation_id=conversation_id,
            user_id=user_id,
            role="assistant",
            input_mode="text",
            raw_content=structured.summary,
            detected_language=structured.language,
            structured_response=structured.model_dump(mode="json"),
            citations_json=[c.model_dump(mode="json") for c in structured.citations],
            grounding_status="verified" if structured.grounding_verified else "unverified",
            trace_id=trace_id,
        )
        session.add(assistant_msg)

        trace_row = AgentTrace(
            trace_id=trace_id,
            conversation_id=conversation_id,
            user_id=user_id,
            document_id=active_doc_id,
            steps_json=[s.model_dump(mode="json") for s in agent_res.steps],
            tool_calls_json=[t.model_dump(mode="json") for t in agent_res.tool_calls],
            provider_name=agent_res.provider_name,
            model_name=agent_res.model_name,
            provider_mode=agent_res.provider_mode,
            total_tokens=agent_res.total_tokens,
            estimated_cost_usd=agent_res.estimated_cost_usd,
            latency_ms=agent_res.latency_ms,
            status=agent_res.status,
            error_message=agent_res.error_message,
        )
        session.add(trace_row)
        conv.updated_at = datetime.now(UTC)

        await session.commit()
        await session.refresh(conv)
        await session.refresh(user_msg)
        await session.refresh(assistant_msg)
        await session.refresh(trace_row)
        return conv, user_msg, assistant_msg, trace_row
