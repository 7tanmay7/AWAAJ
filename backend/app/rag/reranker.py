from __future__ import annotations

import re
from dataclasses import dataclass

from app.rag.embeddings import extract_multilingual_tokens

CRITICAL_TOKEN_RE = re.compile(r"\b(?:\d+(?:[./:-]\d+)*|mg|ml|mcg|rs|inr|hba1c|bp)\b", re.IGNORECASE)


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_title: str
    page_number: int
    section_title: str
    content: str
    vector_score: float
    keyword_score: float
    combined_score: float


def rerank_chunks(query: str, candidates: list[RetrievedChunk], top_k: int = 5) -> list[RetrievedChunk]:
    """Reciprocal-rank + critical-entity overlap reranker that preserves page/section diversity."""
    if not candidates:
        return []

    query_tokens = set(extract_multilingual_tokens(query))
    query_critical = set(m.lower() for m in CRITICAL_TOKEN_RE.findall(query))

    by_vec = sorted(candidates, key=lambda c: c.vector_score, reverse=True)
    by_kw = sorted(candidates, key=lambda c: c.keyword_score, reverse=True)

    vec_rank = {c.chunk_id: i + 1 for i, c in enumerate(by_vec)}
    kw_rank = {c.chunk_id: i + 1 for i, c in enumerate(by_kw)}

    rescored: list[RetrievedChunk] = []
    for cand in candidates:
        rrf = (1.0 / (20 + vec_rank[cand.chunk_id])) + (1.0 / (20 + kw_rank[cand.chunk_id]))
        chunk_tokens = set(extract_multilingual_tokens(cand.content + " " + cand.section_title))
        overlap = len(query_tokens & chunk_tokens) / max(1, len(query_tokens))
        critical_hits = len(query_critical & set(m.lower() for m in CRITICAL_TOKEN_RE.findall(cand.content)))
        critical_bonus = min(0.15, 0.05 * critical_hits)
        signal_gate = min(1.0, max(cand.vector_score, cand.keyword_score) * 2.0)

        final_score = round(
            min(
                1.0,
                ((rrf * 10.0) * 0.30 * signal_gate)
                + cand.combined_score * 0.45
                + overlap * 0.25
                + critical_bonus,
            ),
            4,
        )
        rescored.append(
            RetrievedChunk(
                chunk_id=cand.chunk_id,
                document_id=cand.document_id,
                document_title=cand.document_title,
                page_number=cand.page_number,
                section_title=cand.section_title,
                content=cand.content,
                vector_score=cand.vector_score,
                keyword_score=cand.keyword_score,
                combined_score=final_score,
            )
        )

    rescored.sort(key=lambda c: c.combined_score, reverse=True)
    return rescored[:top_k]
