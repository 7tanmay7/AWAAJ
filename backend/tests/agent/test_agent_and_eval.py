from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import run_understand_agent
from app.core.config import Settings
from app.core.exceptions import ToolExecutionError
from app.evaluation.runner import build_pdf_bytes, run_evaluation_suite
from app.rag.retriever import HybridRetriever
from app.services.document_service import DocumentService
from app.tools.registry import ToolRegistry


@pytest.mark.asyncio
async def test_tool_registry_blocks_unknown_tools_and_deduplicates(
    db_session: AsyncSession,
    test_settings: Settings,
) -> None:
    doc_service = DocumentService(test_settings)
    doc, _ = await doc_service.ingest_pasted_text(
        db_session,
        user_id="user-1",
        title="Rx Note",
        text="Take Metformin 500 mg twice daily (BD) after food.",
    )
    registry = ToolRegistry(
        session=db_session,
        user_id="user-1",
        retriever=HybridRetriever(test_settings),
        max_calls=4,
    )

    with pytest.raises(ToolExecutionError):
        await registry.call_tool("execute_shell", {"cmd": "ls"})

    first = await registry.call_tool(
        "retrieve_document_context",
        {"document_id": doc.id, "query": "Metformin", "top_k": 3},
    )
    assert len(first["chunks"]) >= 1

    second = await registry.call_tool(
        "retrieve_document_context",
        {"document_id": doc.id, "query": "Metformin", "top_k": 3},
    )
    assert second == {"deduplicated": True}
    assert registry.calls_made == 1


@pytest.mark.asyncio
async def test_agent_enforces_user_isolation_and_insufficient_evidence(
    db_session: AsyncSession,
    test_settings: Settings,
) -> None:
    doc_service = DocumentService(test_settings)
    pdf = build_pdf_bytes(["DISCHARGE SUMMARY\nTake Tab Amlodipine 5 mg once daily.\n"])
    doc_a, _ = await doc_service.ingest_bytes(
        db_session,
        user_id="user-a",
        filename="user_a.pdf",
        data=pdf,
        declared_mime="application/pdf",
        title="User A Summary",
    )
    doc_b, _ = await doc_service.ingest_pasted_text(
        db_session,
        user_id="user-b",
        title="User B Secret",
        text="User B takes SecretMedication 900 mg.",
    )

    # User A cannot query User B's document
    res_cross = await run_understand_agent(
        session=db_session,
        settings=test_settings,
        trace_id="t-cross",
        user_id="user-a",
        conversation_id="c-cross",
        document_id=doc_b.id,
        user_message="What medication is listed?",
    )
    assert res_cross.response.response_type == "clarification"

    # Unrelated question on User A's doc abstains cleanly
    res_missing = await run_understand_agent(
        session=db_session,
        settings=test_settings,
        trace_id="t-miss",
        user_id="user-a",
        conversation_id="c-miss",
        document_id=doc_a.id,
        user_message="What is my flight PNR and hotel booking code?",
    )
    assert res_missing.response.response_type == "insufficient_evidence"


@pytest.mark.asyncio
async def test_evaluation_suite_passes_all_cases(test_settings: Settings) -> None:
    report = await run_evaluation_suite(test_settings)
    assert report.summary.total_cases >= 8
    assert report.summary.cross_user_isolation_passed is True
    assert report.summary.pass_rate >= 0.85
    assert report.summary.correct_abstention_rate == 1.0
