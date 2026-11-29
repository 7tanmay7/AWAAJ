# AWAAZ — Architecture & Engineering Decisions

**AWAAZ (Understand. Express. Live Independently.)** is engineered as a modular, evidence-grounded, multilingual AI accessibility platform. This document records the core architectural decisions for the **UNDERSTAND** vertical slice and how **EXPRESS** and **NAVIGATE** extend cleanly on top of the shared core.

## 1. Monorepo Separation

- `backend/` — FastAPI REST service, Pydantic contracts, SQLAlchemy 2.x async ORM, Alembic migrations, PyMuPDF + OCR extraction, hybrid vector/keyword RAG, LangGraph bounded orchestration, validated function-calling registry, STT/TTS adapters, and synthetic evaluation suite.
- `frontend/` — Next.js App Router (TypeScript + Tailwind CSS) mobile-first accessible UI designed for elderly users and users with visual, hearing, speech, or digital-literacy barriers.
- `docs/synthetic_samples/` — Generated synthetic hospital discharge summaries, scanned bills, and Hindi community notices for reproducible verification.

## 2. Database & Vector Storage

- **PostgreSQL + pgvector (Production / Docker)**: `document_chunks.embedding` uses `pgvector` `Vector(384)` with an HNSW cosine index (`ix_chunks_embedding_hnsw`) and a PostgreSQL `GIN` `to_tsvector('simple', content)` index (`ix_chunks_content_gin`) created in [0001_initial_schema.py](backend/alembic/versions/0001_initial_schema.py).
- **Portable SQLite Fallback (Local Dev / CI)**: `VectorType` in [types.py](backend/app/db/types.py) transparently renders `JSON`-serialized float vectors on SQLite while [retriever.py](backend/app/rag/retriever.py) uses vectorized NumPy cosine similarity + BM25 scoring.
- **User Isolation**: Every document, page, chunk, conversation, message, and trace row stores `user_id` and is filtered server-side by the authenticated `user_id`.

## 3. Document Intelligence & Checkpointed Ingestion

1. **Validation** ([security.py](backend/app/core/security.py)): Magic-byte sniffing (`%PDF-`, JPEG, PNG, UTF-8 text), upload size limits, filename sanitization, and per-user SHA-256 duplicate detection.
2. **Extraction & OCR** ([extractor.py](backend/app/rag/extractor.py)):
   - Digital PDFs via PyMuPDF (`fitz`).
   - Image-only/scanned PDFs & JPG/PNG via Tesseract (`eng+hin` when installed) or pure-Python ONNX `rapidocr-onnxruntime`, with explicit confidence warnings and labelled fallback if neither OCR engine is available.
3. **Cleaning & Structure-Aware Chunking** ([cleaner.py](backend/app/rag/cleaner.py), [chunker.py](backend/app/rag/chunker.py)):
   - Preserves dates, dosages (`500 mg`, `1-0-1`), and currency amounts (`Rs. 8,500`) while fixing hyphenated line breaks.
   - Splits along section headings and list/paragraph blocks without crossing page boundaries so every chunk has exact `document_id`, `page_number`, `section_title`, and character offsets.
4. **Checkpointing** ([document_service.py](backend/app/services/document_service.py)): Saves stage checkpoints (`validated` → `extracted` → `chunked` → `embedded` → `indexed`) in `document_checkpoints` and per-page text in `document_pages`, allowing recovery and reprocessing without losing completed extraction work.

## 4. Hybrid RAG & Multilingual Support

- **Cross-Script Embeddings & BM25** ([embeddings.py](backend/app/rag/embeddings.py), [reranker.py](backend/app/rag/reranker.py)):
  - Supports OpenAI (`text-embedding-3-small`, `dimensions=384`) and Gemini (`text-embedding-004`, `outputDimensionality=384`), plus a local deterministic `LocalMultilingualEmbeddingProvider` that bridges English, Hindi (Devanagari), and Romanized Hinglish domain concepts (`dawai`/`दवा`/`medicine`, `kharcha`/`बिल`/`bill`, etc.).
  - Combines semantic cosine similarity with keyword ranking (`ts_rank_cd` on Postgres, BM25 on SQLite) and Reciprocal Rank Fusion + critical-entity overlap reranking.

## 5. Bounded LangGraph Orchestration & Tool Calling

- Orchestrated via `langgraph.graph.StateGraph` ([graph.py](backend/app/agents/graph.py), [nodes.py](backend/app/agents/nodes.py)):
  1. `detect_intent_and_language` — Detects `en`, `hi`, or `hinglish`; gates low-confidence voice transcripts (`< 0.78`) and ambiguous queries into `clarify`.
  2. `check_document_status` — Verifies ownership and `status == 'completed'`.
  3. `retrieve_evidence` — Always runs fresh `retrieve_document_context` per factual turn.
  4. `evaluate_sufficiency` — Computes retrieval strength and detects conflicting dosage instructions across chunks/pages.
  5. `inspect_and_lookup` — Runs `inspect_document_page` and/or `search_verified_knowledge` (for medical abbreviations `OD/BD/TDS/AC/PC`, `HbA1c`, Indian emergency numbers `108/112`).
  6. `synthesize` — Calls configured LLM (`OpenAI`, `Anthropic`, `Gemini`) or the explicitly labelled `FallbackExtractiveLLMProvider` and invokes `generate_accessible_response`.
  7. `validate_grounding` — Verifies structured schema, citation ownership, page bounds (`1..page_count`), and critical numeric/dosage claims against retrieved passages; downgrades ungrounded responses to `insufficient_evidence`.
- **Tool Safety** ([registry.py](backend/app/tools/registry.py)): Whitelisted tools only, strict Pydantic argument validation, `max_calls` cap, per-tool `asyncio.wait_for` timeout, and signature deduplication preventing identical repeat calls.

## 6. Extending to EXPRESS and NAVIGATE

- Backend routers mount under `/api/v1` in [router.py](backend/app/api/v1/router.py). Future `express` and `navigate` modules reuse `core/`, `models/user.py`, `models/conversation.py`, `providers/`, and `voice/` without modifying `understand`.
- Frontend dashboard ([page.tsx](frontend/src/app/page.tsx)) reserves explicit modular slots for EXPRESS and NAVIGATE routes.
