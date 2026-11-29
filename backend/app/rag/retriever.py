from __future__ import annotations

import math
from collections import Counter

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.chunk import DocumentChunk
from app.models.document import Document, DocumentPage
from app.rag.embeddings import (
    EmbeddingProvider,
    extract_multilingual_tokens,
    get_embedding_provider,
)
from app.rag.reranker import RetrievedChunk, rerank_chunks


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(0.0, dot / (norm_a * norm_b))


def _bm25_scores(query_tokens: list[str], docs_tokens: list[list[str]]) -> list[float]:
    if not docs_tokens or not query_tokens:
        return [0.0] * len(docs_tokens)
    n_docs = len(docs_tokens)
    avgdl = sum(len(d) for d in docs_tokens) / max(1, n_docs)
    df: Counter[str] = Counter()
    for doc in docs_tokens:
        df.update(set(doc))

    k1, b = 1.5, 0.75
    raw_scores: list[float] = []
    for doc in docs_tokens:
        tf = Counter(doc)
        dl = len(doc)
        score = 0.0
        for q in query_tokens:
            if tf[q] == 0:
                continue
            idf = math.log((n_docs - df[q] + 0.5) / (df[q] + 0.5) + 1.0)
            denom = tf[q] + k1 * (1 - b + b * (dl / max(1.0, avgdl)))
            score += idf * ((tf[q] * (k1 + 1)) / max(1e-6, denom))
        raw_scores.append(score)

    max_s = max(raw_scores) if raw_scores else 0.0
    if max_s <= 0:
        return [0.0] * len(docs_tokens)
    return [round(s / max_s, 4) for s in raw_scores]


class HybridRetriever:
    """User-isolated hybrid vector + keyword retriever supporting PostgreSQL pgvector and SQLite."""

    def __init__(self, settings: Settings, embedder: EmbeddingProvider | None = None) -> None:
        self.settings = settings
        self.embedder = embedder or get_embedding_provider(settings)

    async def retrieve(
        self,
        session: AsyncSession,
        *,
        user_id: str,
        query: str,
        document_id: str | None = None,
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        query_vec = await self.embedder.embed_query(query)
        dialect_name = session.bind.dialect.name if session.bind is not None else "sqlite"

        if dialect_name == "postgresql":
            return await self._retrieve_postgres(
                session,
                user_id=user_id,
                query=query,
                query_vec=query_vec,
                document_id=document_id,
                top_k=top_k,
            )

        return await self._retrieve_portable(
            session,
            user_id=user_id,
            query=query,
            query_vec=query_vec,
            document_id=document_id,
            top_k=top_k,
        )

    async def _retrieve_postgres(
        self,
        session: AsyncSession,
        *,
        user_id: str,
        query: str,
        query_vec: list[float],
        document_id: str | None,
        top_k: int,
    ) -> list[RetrievedChunk]:
        vec_literal = "[" + ",".join(f"{x:.6f}" for x in query_vec) + "]"
        sql = text(
            """
            SELECT
                c.id AS chunk_id,
                c.document_id AS document_id,
                d.title AS document_title,
                c.page_number AS page_number,
                c.section_title AS section_title,
                c.content AS content,
                GREATEST(0.0, 1.0 - (c.embedding <=> CAST(:qvec AS vector))) AS vec_score,
                ts_rank_cd(to_tsvector('simple', c.content), plainto_tsquery('simple', :qtext)) AS kw_score
            FROM document_chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE c.user_id = :uid
              AND d.user_id = :uid
              AND d.status = 'completed'
              AND (:doc_id IS NULL OR c.document_id = :doc_id)
            ORDER BY (
                0.62 * GREATEST(0.0, 1.0 - (c.embedding <=> CAST(:qvec AS vector))) +
                0.38 * LEAST(1.0, ts_rank_cd(to_tsvector('simple', c.content), plainto_tsquery('simple', :qtext)))
            ) DESC
            LIMIT :lim
            """
        )
        rows = (
            await session.execute(
                sql,
                {
                    "qvec": vec_literal,
                    "qtext": query,
                    "uid": user_id,
                    "doc_id": document_id,
                    "lim": max(top_k * 3, 12),
                },
            )
        ).mappings()

        candidates = [
            RetrievedChunk(
                chunk_id=str(r["chunk_id"]),
                document_id=str(r["document_id"]),
                document_title=str(r["document_title"]),
                page_number=int(r["page_number"]),
                section_title=str(r["section_title"]),
                content=str(r["content"]),
                vector_score=float(r["vec_score"]),
                keyword_score=min(1.0, float(r["kw_score"])),
                combined_score=min(1.0, 0.62 * float(r["vec_score"]) + 0.38 * min(1.0, float(r["kw_score"]))),
            )
            for r in rows
        ]
        return rerank_chunks(query, candidates, top_k=top_k)

    async def _retrieve_portable(
        self,
        session: AsyncSession,
        *,
        user_id: str,
        query: str,
        query_vec: list[float],
        document_id: str | None,
        top_k: int,
    ) -> list[RetrievedChunk]:
        stmt = (
            select(DocumentChunk, Document.title)
            .join(Document, Document.id == DocumentChunk.document_id)
            .where(
                DocumentChunk.user_id == user_id,
                Document.user_id == user_id,
                Document.status == "completed",
            )
        )
        if document_id is not None:
            stmt = stmt.where(DocumentChunk.document_id == document_id)

        result = await session.execute(stmt)
        rows = result.all()
        if not rows:
            return []

        query_tokens = extract_multilingual_tokens(query)
        docs_tokens = [
            extract_multilingual_tokens(f"{chunk.section_title} {chunk.content}")
            for chunk, _ in rows
        ]
        kw_scores = _bm25_scores(query_tokens, docs_tokens)

        candidates: list[RetrievedChunk] = []
        for idx, (chunk, doc_title) in enumerate(rows):
            cos_sim = _cosine_similarity(query_vec, list(chunk.embedding))
            kw = kw_scores[idx]
            combined = round(min(1.0, 0.58 * cos_sim + 0.42 * kw), 4)
            candidates.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    document_title=doc_title,
                    page_number=chunk.page_number,
                    section_title=chunk.section_title,
                    content=chunk.content,
                    vector_score=round(cos_sim, 4),
                    keyword_score=kw,
                    combined_score=combined,
                )
            )

        candidates.sort(key=lambda c: c.combined_score, reverse=True)
        return rerank_chunks(query, candidates[: max(top_k * 3, 12)], top_k=top_k)

    async def inspect_page(
        self,
        session: AsyncSession,
        *,
        user_id: str,
        document_id: str,
        page_number: int,
    ) -> DocumentPage | None:
        stmt = (
            select(DocumentPage)
            .join(Document, Document.id == DocumentPage.document_id)
            .where(
                DocumentPage.user_id == user_id,
                Document.user_id == user_id,
                DocumentPage.document_id == document_id,
                DocumentPage.page_number == page_number,
            )
        )
        return (await session.execute(stmt)).scalar_one_or_none()
