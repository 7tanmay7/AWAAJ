from __future__ import annotations

import io
from pathlib import Path
from uuid import uuid4

import fitz
from PIL import Image, ImageDraw
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.agents.graph import run_understand_agent
from app.core.config import Settings
from app.core.exceptions import AuthorizationError
from app.db.base import Base
from app.evaluation.dataset import EVAL_CASES, STT_WER_SAMPLES, SYNTHETIC_SAMPLE_TEXTS
from app.evaluation.metrics import retrieval_precision_recall, word_error_rate
from app.rag.retriever import HybridRetriever
from app.schemas.evaluation import EvaluationCaseResult, EvaluationReportResponse, EvaluationSummary
from app.services.document_service import DocumentService
from app.tools.awaaz_tools import execute_retrieve_document_context
from app.tools.schemas import RetrieveDocumentContextInput


def build_pdf_bytes(pages: list[str]) -> bytes:
    doc = fitz.open()
    for p_text in pages:
        page = doc.new_page()
        page.insert_text((50, 60), p_text, fontsize=11)
    data = bytes(doc.tobytes())
    doc.close()
    return data


def build_scanned_image_bytes(text: str) -> bytes:
    img = Image.new("RGB", (1100, 760), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    y = 40
    for line in text.split("\n"):
        draw.text((40, y), line, fill=(15, 15, 15))
        y += 32
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


async def run_evaluation_suite(settings: Settings) -> EvaluationReportResponse:
    """Run AWAAZ's isolated synthetic evaluation suite and compute all quality metrics."""
    eval_db_path = Path(settings.storage_path).parent / f"eval_{uuid4().hex[:8]}.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{eval_db_path}", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    doc_service = DocumentService(settings)
    retriever = HybridRetriever(settings)

    user_a = "eval-user-a"
    user_b = "eval-user-b"
    doc_ids: dict[str, str] = {}
    case_results: list[EvaluationCaseResult] = []
    isolation_ok = True

    try:
        async with session_factory() as session:
            # 1. Ingest multi-format synthetic corpus for user_a
            pdf_bytes = build_pdf_bytes(SYNTHETIC_SAMPLE_TEXTS["discharge_pdf"]["pages"])
            d1, _ = await doc_service.ingest_bytes(
                session,
                user_id=user_a,
                filename="discharge_summary.pdf",
                data=pdf_bytes,
                declared_mime="application/pdf",
                title=SYNTHETIC_SAMPLE_TEXTS["discharge_pdf"]["title"],
            )
            doc_ids["discharge_pdf"] = d1.id

            # Scanned hospital bill (PNG via OCR or fallback text if OCR unavailable)
            bill_img = build_scanned_image_bytes(SYNTHETIC_SAMPLE_TEXTS["hospital_bill_scan"]["text"])
            try:
                d2, _ = await doc_service.ingest_bytes(
                    session,
                    user_id=user_a,
                    filename="hospital_bill.png",
                    data=bill_img,
                    declared_mime="image/png",
                    title=SYNTHETIC_SAMPLE_TEXTS["hospital_bill_scan"]["title"],
                )
            except Exception:
                # Fallback to text if OCR engine unavailable in restricted runtime
                d2, _ = await doc_service.ingest_pasted_text(
                    session,
                    user_id=user_a,
                    title=SYNTHETIC_SAMPLE_TEXTS["hospital_bill_scan"]["title"],
                    text=SYNTHETIC_SAMPLE_TEXTS["hospital_bill_scan"]["text"],
                )
            doc_ids["hospital_bill_scan"] = d2.id

            d3, _ = await doc_service.ingest_pasted_text(
                session,
                user_id=user_a,
                title=SYNTHETIC_SAMPLE_TEXTS["hindi_notice"]["title"],
                text=SYNTHETIC_SAMPLE_TEXTS["hindi_notice"]["text"],
            )
            doc_ids["hindi_notice"] = d3.id

            conf_pdf = build_pdf_bytes(SYNTHETIC_SAMPLE_TEXTS["conflicting_rx"]["pages"])
            d4, _ = await doc_service.ingest_bytes(
                session,
                user_id=user_a,
                filename="conflicting_rx.pdf",
                data=conf_pdf,
                declared_mime="application/pdf",
                title=SYNTHETIC_SAMPLE_TEXTS["conflicting_rx"]["title"],
            )
            doc_ids["conflicting_rx"] = d4.id

            d5, _ = await doc_service.ingest_pasted_text(
                session,
                user_id=user_a,
                title=SYNTHETIC_SAMPLE_TEXTS["noisy_ocr_bill"]["title"],
                text=SYNTHETIC_SAMPLE_TEXTS["noisy_ocr_bill"]["text"],
            )
            doc_ids["noisy_ocr_bill"] = d5.id

            # Private doc owned by user_b for isolation check
            d_b, _ = await doc_service.ingest_pasted_text(
                session,
                user_id=user_b,
                title="Private User B Secret Document",
                text="Secret prescription for User B: Take SecretDrug 999 mg daily.",
            )

            # 2. Cross-user isolation verification
            try:
                await execute_retrieve_document_context(
                    RetrieveDocumentContextInput(document_id=d_b.id, query="SecretDrug", top_k=3),
                    session=session,
                    user_id=user_a,
                    retriever=retriever,
                )
                isolation_ok = False
            except AuthorizationError:
                pass

            unscoped_for_a = await retriever.retrieve(session, user_id=user_a, query="SecretDrug 999 mg", top_k=5)
            if any(c.document_id == d_b.id for c in unscoped_for_a):
                isolation_ok = False

            # 3. Execute evaluation cases
            for case in EVAL_CASES:
                doc_id = doc_ids[case.document_key]
                res = await run_understand_agent(
                    session=session,
                    settings=settings,
                    trace_id=f"eval_{case.case_id}",
                    user_id=user_a,
                    conversation_id=f"conv_{case.case_id}",
                    document_id=doc_id,
                    user_message=case.query,
                    input_mode=case.input_mode,
                    transcript_confidence=case.transcript_confidence,
                    transcript_confirmed=case.transcript_confirmed,
                    preferred_language="auto",
                    retriever=retriever,
                )

                retrieved_chunks = await retriever.retrieve(
                    session, user_id=user_a, query=case.query, document_id=doc_id, top_k=5
                )
                prec, rec = retrieval_precision_recall(
                    [c.content for c in retrieved_chunks],
                    case.expected_keywords,
                )

                resp = res.response
                lang_ok = resp.language == case.expected_language
                type_ok = resp.response_type == case.expected_response_type
                grounded = 1.0 if resp.grounding_verified else 0.0

                cit_acc = 1.0
                if case.expected_pages and resp.citations:
                    cited_pages = {c.page_number for c in resp.citations if c.page_number is not None}
                    cit_acc = 1.0 if (cited_pages & set(case.expected_pages)) else 0.0
                elif case.expected_response_type == "explanation" and not resp.citations:
                    cit_acc = 0.0

                abstained: bool | None = None
                if case.expected_response_type == "insufficient_evidence":
                    abstained = resp.response_type == "insufficient_evidence"

                conflict_ok = True
                if case.expect_conflict_warning:
                    conflict_ok = bool(resp.uncertainty_note and "conflict" in resp.uncertainty_note.lower())

                follow_ok = True
                if case.follow_up_query:
                    res2 = await run_understand_agent(
                        session=session,
                        settings=settings,
                        trace_id=f"eval_{case.case_id}_followup",
                        user_id=user_a,
                        conversation_id=f"conv_{case.case_id}",
                        document_id=doc_id,
                        user_message=case.follow_up_query,
                        conversation_history=[{"role": "user", "content": case.query}, {"role": "assistant", "content": resp.summary}],
                        retriever=retriever,
                    )
                    joined_f = res2.response.summary + " " + " ".join(res2.response.simple_points)
                    follow_ok = all(kw.lower() in joined_f.lower() for kw in case.follow_up_keywords)

                passed = lang_ok and type_ok and conflict_ok and follow_ok and (rec >= 0.5 or not case.expected_keywords)
                tool_failures = sum(1 for t in res.tool_calls if t.status == "error")

                case_results.append(
                    EvaluationCaseResult(
                        case_id=case.case_id,
                        category=case.category,
                        language=resp.language,
                        passed=passed,
                        retrieval_precision=prec,
                        retrieval_recall=rec,
                        groundedness_score=grounded,
                        citation_accuracy=cit_acc,
                        abstained_correctly=abstained,
                        language_match=lang_ok,
                        latency_ms=res.latency_ms,
                        tool_calls_count=len(res.tool_calls),
                        tool_failures=tool_failures,
                        total_tokens=res.total_tokens,
                        estimated_cost_usd=res.estimated_cost_usd,
                        isolation_passed=isolation_ok,
                        notes="" if passed else f"type={resp.response_type}, lang={resp.language}, follow={follow_ok}, conflict={conflict_ok}",
                    )
                )
    finally:
        await engine.dispose()
        if eval_db_path.exists():
            eval_db_path.unlink(missing_ok=True)

    n = max(1, len(case_results))
    abstentions = [c.abstained_correctly for c in case_results if c.abstained_correctly is not None]
    total_tools = sum(c.tool_calls_count for c in case_results)
    total_tool_fail = sum(c.tool_failures for c in case_results)
    wer_avg = round(sum(word_error_rate(r, h) for r, h in STT_WER_SAMPLES) / len(STT_WER_SAMPLES), 4)

    summary = EvaluationSummary(
        total_cases=len(case_results),
        passed_cases=sum(1 for c in case_results if c.passed),
        pass_rate=round(sum(1 for c in case_results if c.passed) / n, 4),
        avg_retrieval_precision=round(sum(c.retrieval_precision for c in case_results) / n, 4),
        avg_retrieval_recall=round(sum(c.retrieval_recall for c in case_results) / n, 4),
        avg_groundedness=round(sum(c.groundedness_score for c in case_results) / n, 4),
        avg_citation_accuracy=round(sum(c.citation_accuracy for c in case_results) / n, 4),
        correct_abstention_rate=round(sum(1 for x in abstentions if x) / max(1, len(abstentions)), 4),
        language_id_accuracy=round(sum(1 for c in case_results if c.language_match) / n, 4),
        avg_latency_ms=round(sum(c.latency_ms for c in case_results) / n, 2),
        total_tokens=sum(c.total_tokens for c in case_results),
        total_estimated_cost_usd=round(sum(c.estimated_cost_usd for c in case_results), 6),
        total_tool_calls=total_tools,
        tool_failure_rate=round(total_tool_fail / max(1, total_tools), 4),
        cross_user_isolation_passed=isolation_ok,
        stt_sample_wer=wer_avg,
    )
    return EvaluationReportResponse(
        summary=summary,
        cases=case_results,
        metadata={"eval_mode": "synthetic_end_to_end"},
    )
