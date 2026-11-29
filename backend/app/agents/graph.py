from __future__ import annotations

import time
from dataclasses import dataclass

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.nodes import make_agent_nodes
from app.agents.state import AgentState
from app.core.config import Settings
from app.providers.llm import LLMProvider, get_llm_provider
from app.rag.retriever import HybridRetriever
from app.schemas.agent import AgentStepLog, StructuredAccessibleResponse, ToolCallRecord
from app.tools.registry import ToolRegistry


@dataclass
class AgentExecutionResult:
    trace_id: str
    response: StructuredAccessibleResponse
    steps: list[AgentStepLog]
    tool_calls: list[ToolCallRecord]
    provider_name: str
    model_name: str
    provider_mode: str
    total_tokens: int
    estimated_cost_usd: float
    latency_ms: float
    status: str
    error_message: str | None = None


def _route_after_intent(state: AgentState) -> str:
    if state.get("clarification_needed"):
        return "clarify"
    if state["iterations"] >= state["max_iterations"]:
        return "clarify"
    return "check_document_status"


def _route_after_doc_check(state: AgentState) -> str:
    if state.get("clarification_needed") or state.get("document_status") != "ready":
        return "clarify"
    return "retrieve_evidence"


def _route_after_sufficiency(state: AgentState) -> str:
    if state["iterations"] >= state["max_iterations"]:
        return "synthesize"
    if not state.get("inspected_pages") and not state.get("verified_knowledge"):
        return "inspect_and_lookup"
    return "synthesize"


async def run_understand_agent(
    *,
    session: AsyncSession,
    settings: Settings,
    trace_id: str,
    user_id: str,
    conversation_id: str,
    document_id: str | None,
    user_message: str,
    input_mode: str = "text",
    transcript_confidence: float | None = None,
    transcript_confirmed: bool = True,
    preferred_language: str = "auto",
    conversation_history: list[dict[str, str]] | None = None,
    retriever: HybridRetriever | None = None,
    llm_provider: LLMProvider | None = None,
) -> AgentExecutionResult:
    """Execute the bounded LangGraph UNDERSTAND workflow with validated tool calls."""
    run_start = time.perf_counter()
    active_retriever = retriever or HybridRetriever(settings)
    active_llm = llm_provider or get_llm_provider(settings)
    registry = ToolRegistry(
        session=session,
        user_id=user_id,
        retriever=active_retriever,
        max_calls=settings.agent_max_tool_calls,
        timeout_seconds=settings.agent_tool_timeout_seconds,
    )

    nodes = make_agent_nodes(
        session=session,
        registry=registry,
        llm=active_llm,
        run_start=run_start,
    )

    graph = StateGraph(AgentState)
    for name, fn in nodes.items():
        graph.add_node(name, fn)

    graph.add_edge(START, "detect_intent_and_language")
    graph.add_conditional_edges(
        "detect_intent_and_language",
        _route_after_intent,
        {"clarify": "clarify", "check_document_status": "check_document_status"},
    )
    graph.add_conditional_edges(
        "check_document_status",
        _route_after_doc_check,
        {"clarify": "clarify", "retrieve_evidence": "retrieve_evidence"},
    )
    graph.add_edge("retrieve_evidence", "evaluate_sufficiency")
    graph.add_conditional_edges(
        "evaluate_sufficiency",
        _route_after_sufficiency,
        {"inspect_and_lookup": "inspect_and_lookup", "synthesize": "synthesize"},
    )
    graph.add_edge("inspect_and_lookup", "synthesize")
    graph.add_edge("synthesize", "validate_grounding")
    graph.add_edge("validate_grounding", END)
    graph.add_edge("clarify", END)

    compiled = graph.compile()
    initial_state: AgentState = {
        "trace_id": trace_id,
        "user_id": user_id,
        "conversation_id": conversation_id,
        "document_id": document_id,
        "user_message": user_message,
        "input_mode": input_mode,
        "transcript_confidence": transcript_confidence,
        "transcript_confirmed": transcript_confirmed,
        "preferred_language": preferred_language,
        "detected_language": "en",
        "intent": "general_question",
        "document_status": "unknown",
        "document_title": None,
        "document_page_count": 0,
        "conversation_history": conversation_history or [],
        "retrieved_chunks": [],
        "inspected_pages": [],
        "verified_knowledge": [],
        "conflict_note": None,
        "evidence_sufficient": False,
        "clarification_needed": False,
        "clarification_payload": None,
        "candidate_response": None,
        "final_response": None,
        "steps": [],
        "iterations": 0,
        "max_iterations": settings.agent_max_iterations,
        "token_budget": settings.agent_token_budget,
        "tokens_used": 0,
        "estimated_cost_usd": 0.0,
        "provider_name": active_llm.provider_name,
        "model_name": active_llm.model_name,
        "provider_mode": active_llm.mode,
        "should_terminate": False,
        "error": None,
    }

    final_state = await compiled.ainvoke(initial_state)
    elapsed_ms = round((time.perf_counter() - run_start) * 1000, 2)
    final_resp = final_state["final_response"]
    assert final_resp is not None

    return AgentExecutionResult(
        trace_id=trace_id,
        response=final_resp,
        steps=final_state["steps"],
        tool_calls=registry.records,
        provider_name=final_state["provider_name"],
        model_name=final_state["model_name"],
        provider_mode=final_state["provider_mode"],
        total_tokens=final_state["tokens_used"],
        estimated_cost_usd=final_state["estimated_cost_usd"],
        latency_ms=elapsed_ms,
        status="completed",
    )
