# AGENTS_AND_SKILLS.md — AWAAZ Tools & Capabilities

## Dedicated AWAAZ Tools (`backend/app/tools/`)

Every tool has a strict Pydantic JSON input schema in [schemas.py](backend/app/tools/schemas.py) and is executed through `ToolRegistry` in [registry.py](backend/app/tools/registry.py) with user/document ownership verification, timeouts, and duplicate-call suppression.

| Tool | Purpose | Key Guardrails |
|---|---|---|
| `retrieve_document_context` | Hybrid semantic + keyword retrieval from the active user's document chunks | Verifies `doc.user_id == user_id` and `status == 'completed'` |
| `inspect_document_page` | Fetches full cleaned text and OCR metadata for a specific page (`1..page_count`) | Rejects cross-user document IDs and out-of-range pages |
| `search_verified_knowledge` | Queries AWAAZ's curated reference base (`OD/BD/TDS`, `AC/PC`, `HbA1c`, India `108`/`112`) | Citations tagged `source_type="verified_knowledge"` separately from user documents |
| `request_clarification` | Emits a structured clarification prompt with suggested options | Triggered for ambiguous queries, multi-doc ambiguity, or low-confidence voice transcripts |
| `generate_accessible_response` | Validates structured explanation payload (`summary`, `simple_points`, `action_steps`, `spoken_text`, `citations`) | Followed by deterministic `validate_grounding` verification |

## Voice & Document Pipeline Capabilities

- **Multilingual Speech Refiner** ([stt.py](backend/app/voice/stt.py)): Cleans hesitation fillers (`umm`, `uhh`, `err`, stutters) while preserving exact numbers, dates, and dosages, and flags uncertain numeric spans for confirmation.
- **Document Intelligence** ([extractor.py](backend/app/rag/extractor.py), [chunker.py](backend/app/rag/chunker.py)): PyMuPDF + RapidOCR/Tesseract OCR + structure-aware page-bound chunking + checkpointed recovery ([document_service.py](backend/app/services/document_service.py)).
- **Evaluation Harness** ([runner.py](backend/app/evaluation/runner.py)): Measures retrieval precision/recall, groundedness, citation accuracy, abstention rate, language ID accuracy, WER, latency, token usage, and cross-user isolation.
