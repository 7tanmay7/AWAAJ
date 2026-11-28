from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.document import Document
from app.rag.embeddings import extract_multilingual_tokens
from app.rag.retriever import HybridRetriever
from app.tools.schemas import (
    GenerateAccessibleResponseInput,
    InspectDocumentPageInput,
    RequestClarificationInput,
    RetrieveDocumentContextInput,
    SearchVerifiedKnowledgeInput,
)

VERIFIED_KNOWLEDGE_BASE: list[dict[str, Any]] = [
    {
        "id": "kb-rx-od-bd-tds",
        "term": "Prescription Frequency Abbreviations (OD / BD / TDS / HS / SOS)",
        "keywords": ["od", "bd", "tds", "hs", "sos", "1-0-1", "1-1-1", "0-0-1", "dosage", "dawai", "दवा"],
        "explanation": "Common prescription codes: OD = once a day, BD or 1-0-1 = twice a day (morning and night), TDS or 1-1-1 = three times a day, HS = at bedtime, SOS = only when needed.",
    },
    {
        "id": "kb-rx-ac-pc",
        "term": "Meal Timing Abbreviations (AC / PC)",
        "keywords": ["ac", "pc", "before food", "after food", "khane", "khana", "meal", "खाना"],
        "explanation": "AC (ante cibum) means before a meal; PC (post cibum) means after a meal.",
    },
    {
        "id": "kb-lab-hba1c",
        "term": "HbA1c Blood Test Reference",
        "keywords": ["hba1c", "a1c", "sugar", "glucose", "diabetes", "blood", "khoon", "जांच"],
        "explanation": "HbA1c reflects average blood sugar over roughly 2 to 3 months. Discuss your exact target range with your treating doctor.",
    },
    {
        "id": "kb-india-helplines",
        "term": "India Emergency & Health Helpline Numbers",
        "keywords": ["emergency", "ambulance", "helpline", "108", "112", "chest pain", "fever", "तुरंत", "इमरजेंसी"],
        "explanation": "In India, dial 112 for general emergencies or 108 for ambulance services if urgent symptoms appear.",
    },
    {
        "id": "kb-discharge-checklist",
        "term": "Hospital Discharge & Billing Verification Checklist",
        "keywords": ["discharge", "bill", "insurance", "claim", "receipt", "follow", "followup", "बिल"],
        "explanation": "Keep the signed discharge summary, itemized final bill, payment receipts, and follow-up appointment slip together for insurance claims and follow-up visits.",
    },
]


async def execute_retrieve_document_context(
    args: RetrieveDocumentContextInput,
    *,
    session: AsyncSession,
    user_id: str,
    retriever: HybridRetriever,
) -> dict[str, Any]:
    if args.document_id:
        doc = await session.get(Document, args.document_id)
        if doc is None:
            raise NotFoundError("Document not found.")
        if doc.user_id != user_id:
            raise AuthorizationError("Cross-user document retrieval is forbidden.")

    chunks = await retriever.retrieve(
        session,
        user_id=user_id,
        query=args.query,
        document_id=args.document_id,
        top_k=args.top_k,
    )
    return {
        "chunks": [
            {
                "chunk_id": c.chunk_id,
                "document_id": c.document_id,
                "document_title": c.document_title,
                "page_number": c.page_number,
                "section_title": c.section_title,
                "content": c.content,
                "vector_score": c.vector_score,
                "keyword_score": c.keyword_score,
                "combined_score": c.combined_score,
            }
            for c in chunks
        ]
    }


async def execute_inspect_document_page(
    args: InspectDocumentPageInput,
    *,
    session: AsyncSession,
    user_id: str,
    retriever: HybridRetriever,
) -> dict[str, Any]:
    doc = await session.get(Document, args.document_id)
    if doc is None:
        raise NotFoundError("Document not found.")
    if doc.user_id != user_id:
        raise AuthorizationError("Cross-user page inspection is forbidden.")

    page = await retriever.inspect_page(
        session,
        user_id=user_id,
        document_id=args.document_id,
        page_number=args.page_number,
    )
    if page is None:
        return {
            "found": False,
            "document_id": args.document_id,
            "page_number": args.page_number,
            "text": "",
        }
    return {
        "found": True,
        "document_id": args.document_id,
        "document_title": doc.title,
        "page_number": page.page_number,
        "extraction_method": page.extraction_method,
        "ocr_confidence": page.ocr_confidence,
        "text": page.cleaned_text,
    }


async def execute_search_verified_knowledge(
    args: SearchVerifiedKnowledgeInput,
) -> dict[str, Any]:
    q_tokens = set(extract_multilingual_tokens(args.query))
    scored: list[tuple[int, dict[str, Any]]] = []
    for entry in VERIFIED_KNOWLEDGE_BASE:
        entry_tokens = set(
            extract_multilingual_tokens(" ".join(entry["keywords"]) + " " + entry["term"])
        )
        hits = len(q_tokens & entry_tokens)
        if hits > 0:
            scored.append((hits, entry))
    scored.sort(key=lambda x: x[0], reverse=True)
    return {"items": [item for _, item in scored[: args.top_k]]}


async def execute_request_clarification(args: RequestClarificationInput) -> dict[str, Any]:
    return {
        "needed": True,
        "question": args.question,
        "reason": args.reason,
        "suggested_options": args.suggested_options,
    }


async def execute_generate_accessible_response(args: GenerateAccessibleResponseInput) -> dict[str, Any]:
    return args.model_dump()
