from __future__ import annotations

import re
import time
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.state import AgentState
from app.models.document import Document
from app.providers.llm import (
    INSUFFICIENT_MESSAGES,
    SAFETY_DISCLAIMERS,
    LLMProvider,
)
from app.rag.embeddings import extract_multilingual_tokens
from app.rag.reranker import RetrievedChunk
from app.schemas.agent import (
    ActionStep,
    AgentStepLog,
    CitationItem,
    ClarificationPayload,
    StructuredAccessibleResponse,
)
from app.tools.registry import ToolRegistry
from app.voice.language import detect_language

KB_TRIGGER_RE = re.compile(
    r"\b(?:od|bd|tds|hs|sos|ac|pc|hba1c|1-0-1|1-1-1|0-0-1|emergency|108|112|insurance|discharge)\b",
    re.IGNORECASE,
)
PAGE_REF_RE = re.compile(r"\bpage\s*(\d+)\b", re.IGNORECASE)
CRITICAL_SPAN_RE = re.compile(r"\b\d+(?:[./:-]\d+)*(?:\s*(?:mg|ml|mcg|rs|inr|%))?\b", re.IGNORECASE)
DOSAGE_LINE_RE = re.compile(r"([A-Za-z]{4,})\s+(\d+\s*(?:mg|ml|mcg))\b", re.IGNORECASE)


def _log_step(state: AgentState, step: str, detail: str, start_time: float) -> list[AgentStepLog]:
    return state["steps"] + [
        AgentStepLog(
            step=step,
            detail=detail,
            timestamp_ms=round((time.perf_counter() - start_time) * 1000, 2),
        )
    ]


def _classify_intent(text: str) -> str:
    lowered = text.lower()
    if any(k in lowered for k in ("medicine", "tablet", "dawai", "dava", "dose", "dosage", "goli", "दवा", "गोली")):
        return "medications"
    if any(k in lowered for k in ("bill", "amount", "rupaye", "kharcha", "charge", "total", "payment", "बिल", "रुपये")):
        return "billing"
    if any(k in lowered for k in ("follow", "date", "tarikh", "visit", "dubara", "appointment", "तारीख", "दोबारा")):
        return "followup"
    if any(k in lowered for k in ("lab", "test", "blood", "hba1c", "sugar", "report", "जांच", "खून")):
        return "lab_report"
    if any(k in lowered for k in ("summary", "explain", "samjhao", "batao", "समझा", "बताओ")):
        return "summary"
    tokens = extract_multilingual_tokens(text)
    if len(tokens) < 2:
        return "ambiguous"
    return "general_question"


def _detect_conflicts(chunks: list[dict[str, Any]]) -> str | None:
    """Detect contradictory dosage numbers for the same medicine across chunks."""
    med_dosages: dict[str, set[str]] = {}
    for c in chunks:
        for med, dose in DOSAGE_LINE_RE.findall(c.get("content", "")):
            key = med.lower()
            med_dosages.setdefault(key, set()).add(dose.lower().replace(" ", ""))
    conflicts = [f"{m.title()} ({', '.join(sorted(ds))})" for m, ds in med_dosages.items() if len(ds) > 1]
    if conflicts:
        return (
            "Conflicting instructions detected in document for: "
            + "; ".join(conflicts)
            + ". Please confirm the exact dose with your doctor before taking."
        )
    return None


def make_agent_nodes(
    *,
    session: AsyncSession,
    registry: ToolRegistry,
    llm: LLMProvider,
    run_start: float,
) -> dict[str, Any]:
    async def detect_intent_and_language(state: AgentState) -> dict[str, Any]:
        lang_res = detect_language(state["user_message"])
        pref = state["preferred_language"]
        target_lang = pref if pref in ("en", "hi", "hinglish") else lang_res.language
        intent = _classify_intent(state["user_message"])

        if (
            state["input_mode"] == "voice"
            and state["transcript_confidence"] is not None
            and state["transcript_confidence"] < 0.78
            and not state["transcript_confirmed"]
        ):
            q = (
                f'I heard: "{state["user_message"]}". Could you confirm if this is right before I answer?'
                if target_lang == "en"
                else (
                    f'Maine suna: "{state["user_message"]}". Kya yeh sahi hai? Confirm karein.'
                    if target_lang == "hinglish"
                    else f'मैंने सुना: "{state["user_message"]}"। कृपया पुष्टि करें कि क्या यह सही है?'
                )
            )
            clar = ClarificationPayload(
                needed=True,
                question=q,
                reason="Low voice recognition confidence; confirmation required to avoid misreading numbers or names.",
                suggested_options=["Yes, this is correct", "Let me repeat or type it"],
            )
            return {
                "detected_language": target_lang,
                "intent": intent,
                "clarification_needed": True,
                "clarification_payload": clar,
                "iterations": state["iterations"] + 1,
                "steps": _log_step(state, "detect_intent_and_language", f"lang={target_lang}, low_voice_conf", run_start),
            }

        if intent == "ambiguous":
            q = (
                "Could you tell me a little more about what you want explained—medicines, bill amount, test results, or follow-up date?"
                if target_lang == "en"
                else (
                    "Kripya batayein aap document mein kya samajhna chahte hain—dawai, bill, test report ya agli date?"
                    if target_lang == "hinglish"
                    else "कृपया बताएं आप दस्तावेज़ में क्या समझना चाहते हैं—दवाइयाँ, बिल, जांच रिपोर्ट या अगली तारीख?"
                )
            )
            return {
                "detected_language": target_lang,
                "intent": intent,
                "clarification_needed": True,
                "clarification_payload": ClarificationPayload(
                    needed=True,
                    question=q,
                    reason="Question is too short or ambiguous.",
                    suggested_options=["Explain medicines", "Explain bill total", "Next follow-up date"],
                ),
                "iterations": state["iterations"] + 1,
                "steps": _log_step(state, "detect_intent_and_language", f"lang={target_lang}, ambiguous_intent", run_start),
            }

        return {
            "detected_language": target_lang,
            "intent": intent,
            "iterations": state["iterations"] + 1,
            "steps": _log_step(state, "detect_intent_and_language", f"lang={target_lang}, intent={intent}", run_start),
        }

    async def check_document_status(state: AgentState) -> dict[str, Any]:
        doc_id = state["document_id"]
        user_id = state["user_id"]
        lang = state["detected_language"]

        if doc_id:
            doc = await session.get(Document, doc_id)
            if doc is None:
                return {
                    "document_status": "missing",
                    "clarification_needed": True,
                    "clarification_payload": ClarificationPayload(
                        needed=True,
                        question="I cannot find that document. Please upload or select a document first.",
                        reason="Referenced document does not exist.",
                    ),
                    "steps": _log_step(state, "check_document_status", "document_not_found", run_start),
                }
            if doc.user_id != user_id:
                return {
                    "document_status": "unauthorized",
                    "clarification_needed": True,
                    "clarification_payload": ClarificationPayload(
                        needed=True,
                        question="You do not have access to that document. Please select one of your own documents.",
                        reason="Cross-user document access blocked.",
                    ),
                    "steps": _log_step(state, "check_document_status", "unauthorized_document", run_start),
                }
            if doc.status != "completed":
                return {
                    "document_status": doc.status,
                    "document_title": doc.title,
                    "clarification_needed": True,
                    "clarification_payload": ClarificationPayload(
                        needed=True,
                        question=f'Your document "{doc.title}" is currently {doc.status}. Please wait a moment or reprocess it.',
                        reason=f"Document status is {doc.status}.",
                    ),
                    "steps": _log_step(state, "check_document_status", f"status={doc.status}", run_start),
                }
            return {
                "document_status": "ready",
                "document_title": doc.title,
                "document_page_count": doc.page_count,
                "steps": _log_step(state, "check_document_status", f"ready:{doc.title} ({doc.page_count}p)", run_start),
            }

        user_docs = (
            await session.execute(
                select(Document)
                .where(Document.user_id == user_id, Document.status == "completed")
                .order_by(Document.created_at.desc())
            )
        ).scalars().all()

        if len(user_docs) == 0:
            msg = (
                "Please upload a document (PDF, photo, or pasted text) so I can explain it for you."
                if lang == "en"
                else (
                    "Kripya pehle apna document (PDF, photo ya text) upload karein."
                    if lang == "hinglish"
                    else "कृपया पहले अपना दस्तावेज़ (PDF, फोटो या टेक्स्ट) अपलोड करें।"
                )
            )
            return {
                "document_status": "missing",
                "clarification_needed": True,
                "clarification_payload": ClarificationPayload(
                    needed=True,
                    question=msg,
                    reason="No completed documents exist for user.",
                ),
                "steps": _log_step(state, "check_document_status", "no_user_documents", run_start),
            }

        if len(user_docs) == 1:
            doc = user_docs[0]
            return {
                "document_id": doc.id,
                "document_status": "ready",
                "document_title": doc.title,
                "document_page_count": doc.page_count,
                "steps": _log_step(state, "check_document_status", f"auto_selected:{doc.title}", run_start),
            }

        return {
            "document_status": "ambiguous",
            "clarification_needed": True,
            "clarification_payload": ClarificationPayload(
                needed=True,
                question="You have multiple documents uploaded. Which document would you like me to explain?",
                reason="Multiple active documents found without selection.",
                suggested_options=[d.title for d in user_docs[:4]],
            ),
            "steps": _log_step(state, "check_document_status", "multiple_docs_clarify", run_start),
        }

    async def retrieve_evidence(state: AgentState) -> dict[str, Any]:
        res = await registry.call_tool(
            "retrieve_document_context",
            {
                "document_id": state["document_id"],
                "query": state["user_message"],
                "top_k": 5,
            },
        )
        chunks = res.get("chunks", [])
        return {
            "retrieved_chunks": chunks,
            "iterations": state["iterations"] + 1,
            "steps": _log_step(state, "retrieve_evidence", f"retrieved={len(chunks)}", run_start),
        }

    async def evaluate_sufficiency(state: AgentState) -> dict[str, Any]:
        chunks = state["retrieved_chunks"]
        top_score = max((c.get("combined_score", 0.0) for c in chunks), default=0.0)
        conflict = _detect_conflicts(chunks)
        sufficient = len(chunks) > 0 and top_score >= 0.20

        needs_kb = bool(KB_TRIGGER_RE.search(state["user_message"])) or any(
            KB_TRIGGER_RE.search(c.get("content", "")) for c in chunks[:2]
        )
        needs_page_inspect = bool(PAGE_REF_RE.search(state["user_message"])) or (
            0.12 <= top_score < 0.35 and state["document_page_count"] >= 1
        )
        return {
            "conflict_note": conflict,
            "evidence_sufficient": sufficient,
            "iterations": state["iterations"] + 1,
            "steps": _log_step(
                state,
                "evaluate_sufficiency",
                f"top_score={top_score:.3f}, sufficient={sufficient}, needs_kb={needs_kb}, needs_page={needs_page_inspect}",
                run_start,
            ),
        }

    async def inspect_and_lookup(state: AgentState) -> dict[str, Any]:
        chunks = list(state["retrieved_chunks"])
        inspected = list(state["inspected_pages"])
        kb_items = list(state["verified_knowledge"])

        page_match = PAGE_REF_RE.search(state["user_message"])
        target_page: int | None = None
        if page_match:
            target_page = int(page_match.group(1))
        elif chunks and chunks[0].get("combined_score", 0.0) < 0.35:
            target_page = int(chunks[0].get("page_number", 1))
        elif not chunks and state["document_page_count"] >= 1:
            target_page = 1

        if (
            target_page
            and state["document_id"]
            and target_page <= max(1, state["document_page_count"])
            and registry.calls_made < registry.max_calls
        ):
            page_res = await registry.call_tool(
                "inspect_document_page",
                {"document_id": state["document_id"], "page_number": target_page},
            )
            if page_res.get("found") and page_res.get("text"):
                inspected.append(page_res)
                if not any(c.get("page_number") == target_page for c in chunks):
                    chunks.append(
                        {
                            "chunk_id": f"page-{state['document_id']}-{target_page}",
                            "document_id": state["document_id"],
                            "document_title": page_res.get(
                                "document_title", state["document_title"] or "Document"
                            ),
                            "page_number": target_page,
                            "section_title": f"Page {target_page}",
                            "content": page_res["text"][:1200],
                            "vector_score": 0.25,
                            "keyword_score": 0.25,
                            "combined_score": 0.25,
                        }
                    )

        combined_query = state["user_message"] + " " + " ".join(c.get("content", "")[:250] for c in chunks[:2])
        if KB_TRIGGER_RE.search(combined_query) and registry.calls_made < registry.max_calls:
            kb_res = await registry.call_tool(
                "search_verified_knowledge",
                {"query": combined_query[:450], "top_k": 2},
            )
            kb_items.extend(kb_res.get("items", []))

        return {
            "retrieved_chunks": chunks,
            "inspected_pages": inspected,
            "verified_knowledge": kb_items,
            "evidence_sufficient": len(chunks) > 0,
            "iterations": state["iterations"] + 1,
            "steps": _log_step(
                state,
                "inspect_and_lookup",
                f"inspected_pages={len(inspected)}, kb_items={len(kb_items)}",
                run_start,
            ),
        }

    async def clarify_node(state: AgentState) -> dict[str, Any]:
        payload = state["clarification_payload"] or ClarificationPayload(
            needed=True,
            question="Could you please clarify what you would like to know?",
            reason="Clarification needed.",
        )
        await registry.call_tool(
            "request_clarification",
            {
                "question": payload.question,
                "reason": payload.reason,
                "suggested_options": payload.suggested_options,
            },
        )
        lang = state["detected_language"]
        resp = StructuredAccessibleResponse(
            response_type="clarification",
            language=lang,  # type: ignore[arg-type]
            summary=payload.question,
            simple_points=[],
            action_steps=[ActionStep(step_number=1, instruction=payload.question, emphasis="important")],
            spoken_text=payload.question,
            uncertainty_note=payload.reason,
            safety_disclaimer=SAFETY_DISCLAIMERS.get(lang, SAFETY_DISCLAIMERS["en"]),
            citations=[],
            clarification=payload,
            grounding_verified=True,
            provider_mode="fallback_extractive" if llm.mode != "live" else "live",
        )
        return {
            "candidate_response": resp,
            "final_response": resp,
            "should_terminate": True,
            "steps": _log_step(state, "clarify", "clarification_issued", run_start),
        }

    async def synthesize_node(state: AgentState) -> dict[str, Any]:
        lang = state["detected_language"]
        chunks = [
            RetrievedChunk(
                chunk_id=str(c["chunk_id"]),
                document_id=str(c["document_id"]),
                document_title=str(c["document_title"]),
                page_number=int(c["page_number"]),
                section_title=str(c["section_title"]),
                content=str(c["content"]),
                vector_score=float(c.get("vector_score", 0.0)),
                keyword_score=float(c.get("keyword_score", 0.0)),
                combined_score=float(c.get("combined_score", 0.0)),
            )
            for c in state["retrieved_chunks"]
        ]

        if state["tokens_used"] >= state["token_budget"]:
            resp = StructuredAccessibleResponse(
                response_type="insufficient_evidence",
                language=lang,  # type: ignore[arg-type]
                summary=INSUFFICIENT_MESSAGES.get(lang, INSUFFICIENT_MESSAGES["en"]),
                simple_points=[],
                action_steps=[],
                spoken_text=INSUFFICIENT_MESSAGES.get(lang, INSUFFICIENT_MESSAGES["en"]),
                uncertainty_note="Token budget limit reached before generation.",
                safety_disclaimer=SAFETY_DISCLAIMERS.get(lang, SAFETY_DISCLAIMERS["en"]),
                citations=[],
                grounding_verified=True,
                provider_mode="fallback_extractive" if llm.mode != "live" else "live",
            )
            return {
                "candidate_response": resp,
                "steps": _log_step(state, "synthesize", "token_budget_reached", run_start),
            }

        gen = await llm.generate_explanation(
            question=state["user_message"],
            language=lang,
            evidence_chunks=chunks,
            knowledge_items=state["verified_knowledge"],
            conversation_history=state["conversation_history"],
            conflict_note=state["conflict_note"],
        )

        chunk_map = {c.chunk_id: c for c in chunks}
        kb_map = {k["id"]: k for k in state["verified_knowledge"]}
        citations: list[CitationItem] = []

        for cid in gen.cited_chunk_ids:
            if cid in chunk_map:
                c = chunk_map[cid]
                citations.append(
                    CitationItem(
                        citation_id=cid,
                        source_type="document",
                        document_id=c.document_id,
                        document_title=c.document_title,
                        page_number=c.page_number,
                        section_title=c.section_title,
                        chunk_id=c.chunk_id,
                        excerpt=c.content[:320],
                        relevance_score=min(1.0, max(0.0, c.combined_score)),
                        verified_in_retrieval=True,
                    )
                )

        for kid in gen.cited_knowledge_ids:
            if kid in kb_map:
                k = kb_map[kid]
                citations.append(
                    CitationItem(
                        citation_id=kid,
                        source_type="verified_knowledge",
                        document_id=None,
                        document_title="AWAAZ Verified Reference Knowledge",
                        page_number=None,
                        section_title=k["term"],
                        chunk_id=None,
                        excerpt=k["explanation"][:320],
                        relevance_score=0.9,
                        verified_in_retrieval=True,
                    )
                )

        if registry.calls_made < registry.max_calls:
            await registry.call_tool(
                "generate_accessible_response",
                {
                    "response_type": gen.response_type,
                    "language": lang,
                    "summary": gen.summary,
                    "simple_points": gen.simple_points,
                    "action_steps": [s.model_dump() for s in gen.action_steps],
                    "spoken_text": gen.spoken_text,
                    "uncertainty_note": gen.uncertainty_note,
                    "citation_ids": [c.citation_id for c in citations],
                },
            )

        resp = StructuredAccessibleResponse(
            response_type=gen.response_type,  # type: ignore[arg-type]
            language=lang,  # type: ignore[arg-type]
            summary=gen.summary,
            simple_points=gen.simple_points,
            action_steps=gen.action_steps,
            spoken_text=gen.spoken_text,
            uncertainty_note=gen.uncertainty_note,
            safety_disclaimer=SAFETY_DISCLAIMERS.get(lang, SAFETY_DISCLAIMERS["en"]),
            citations=citations,
            grounding_verified=False,
            provider_mode="live" if gen.provider_mode == "live" else "fallback_extractive",
        )
        return {
            "candidate_response": resp,
            "tokens_used": state["tokens_used"] + gen.tokens_used,
            "estimated_cost_usd": round(state["estimated_cost_usd"] + gen.estimated_cost_usd, 6),
            "provider_name": gen.provider_name,
            "model_name": gen.model_name,
            "provider_mode": gen.provider_mode,
            "iterations": state["iterations"] + 1,
            "steps": _log_step(state, "synthesize", f"type={gen.response_type}, citations={len(citations)}", run_start),
        }

    async def validate_grounding_node(state: AgentState) -> dict[str, Any]:
        cand = state["candidate_response"]
        if cand is None:
            return {"should_terminate": True}

        if cand.response_type != "explanation":
            validated = cand.model_copy(update={"grounding_verified": True})
            return {
                "final_response": validated,
                "should_terminate": True,
                "steps": _log_step(state, "validate_grounding", f"pass_non_explanation:{cand.response_type}", run_start),
            }

        issues: list[str] = []
        valid_chunk_ids = {str(c["chunk_id"]) for c in state["retrieved_chunks"]}
        valid_kb_ids = {str(k["id"]) for k in state["verified_knowledge"]}
        max_page = max(1, state["document_page_count"])

        verified_citations: list[CitationItem] = []
        for cit in cand.citations:
            if cit.source_type == "document":
                if cit.chunk_id not in valid_chunk_ids:
                    issues.append(f"Citation {cit.citation_id} not found in retrieved chunks.")
                    continue
                if cit.page_number is None or cit.page_number < 1 or cit.page_number > max_page:
                    issues.append(f"Cited page {cit.page_number} out of document range (1..{max_page}).")
                    continue
            elif cit.source_type == "verified_knowledge" and cit.citation_id not in valid_kb_ids:
                issues.append(f"Knowledge citation {cit.citation_id} not verified.")
                continue
            verified_citations.append(cit)

        if not verified_citations:
            issues.append("No verified document citations support this explanation.")

        evidence_corpus = " ".join(
            [c.get("content", "") for c in state["retrieved_chunks"]]
            + [k.get("explanation", "") for k in state["verified_knowledge"]]
        ).lower()
        normalized_corpus = re.sub(r",(?=\d{3}\b)", "", evidence_corpus)
        for pt in cand.simple_points:
            body = re.sub(r"\(Page\s+\d+\)$", "", pt).strip()
            for span in CRITICAL_SPAN_RE.findall(body):
                norm_span = re.sub(r",(?=\d{3}\b)", "", span.lower().strip())
                digits_only = re.sub(r"[^\d./:-]", "", norm_span)
                if (
                    len(norm_span) >= 2
                    and norm_span not in normalized_corpus
                    and (not digits_only or digits_only not in normalized_corpus)
                ):
                    issues.append(f"Unverified numeric/dosage value in claim: {span}")

        if issues:
            lang = state["detected_language"]
            downgraded = StructuredAccessibleResponse(
                response_type="insufficient_evidence",
                language=lang,  # type: ignore[arg-type]
                summary=INSUFFICIENT_MESSAGES.get(lang, INSUFFICIENT_MESSAGES["en"]),
                simple_points=[],
                action_steps=[
                    ActionStep(
                        step_number=1,
                        instruction="Please check the uploaded document directly or ask about a specific section.",
                        emphasis="important",
                    )
                ],
                spoken_text=INSUFFICIENT_MESSAGES.get(lang, INSUFFICIENT_MESSAGES["en"]),
                uncertainty_note="; ".join(issues),
                safety_disclaimer=SAFETY_DISCLAIMERS.get(lang, SAFETY_DISCLAIMERS["en"]),
                citations=verified_citations,
                grounding_verified=False,
                grounding_issues=issues,
                provider_mode=cand.provider_mode,
            )
            return {
                "final_response": downgraded,
                "should_terminate": True,
                "steps": _log_step(state, "validate_grounding", f"failed:{len(issues)} issues", run_start),
            }

        verified = cand.model_copy(
            update={"citations": verified_citations, "grounding_verified": True, "grounding_issues": []}
        )
        return {
            "final_response": verified,
            "should_terminate": True,
            "steps": _log_step(state, "validate_grounding", f"verified:{len(verified_citations)} citations", run_start),
        }

    return {
        "detect_intent_and_language": detect_intent_and_language,
        "check_document_status": check_document_status,
        "retrieve_evidence": retrieve_evidence,
        "evaluate_sufficiency": evaluate_sufficiency,
        "inspect_and_lookup": inspect_and_lookup,
        "clarify": clarify_node,
        "synthesize": synthesize_node,
        "validate_grounding": validate_grounding_node,
    }
