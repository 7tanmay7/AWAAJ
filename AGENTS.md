# AGENTS.md — AWAAZ Agent Orchestration & Safety Rules

This document defines the bounded agent architecture, state transitions, tool permissions, and factual-grounding guardrails implemented in AWAAZ (`backend/app/agents/` and `backend/app/tools/`).

## 1. Bounded LangGraph Workflow (`StateGraph`)

Implemented in [graph.py](backend/app/agents/graph.py), [nodes.py](backend/app/agents/nodes.py), and [state.py](backend/app/agents/state.py):

1. `detect_intent_and_language` — Detects `en`, `hi`, or `hinglish`; routes low-confidence voice transcripts (`< 0.78` and unconfirmed) or overly ambiguous queries to `clarify`.
2. `check_document_status` — Verifies document ownership (`doc.user_id == user_id`) and `status == 'completed'`. Never accesses another user's documents.
3. `retrieve_evidence` — Executes `retrieve_document_context` via `ToolRegistry` on every factual turn (even follow-ups) rather than trusting prior assistant turns blindly.
4. `evaluate_sufficiency` — Computes retrieval strength and detects conflicting dosage instructions across chunks/pages (`_detect_conflicts`).
5. `inspect_and_lookup` — Calls `inspect_document_page` and/or `search_verified_knowledge` when page-level verification or medical abbreviation lookup is needed.
6. `synthesize` — Generates a structured `StructuredAccessibleResponse` via the active LLM adapter (`Gemini`, `OpenAI`, `Anthropic`, or labelled `FallbackExtractiveLLMProvider`) within `AGENT_TOKEN_BUDGET`.
7. `validate_grounding` — Deterministically checks structured schema, citation chunk existence, page bounds (`1..page_count`), and critical numeric/dosage claims against retrieved evidence. Downgrades ungrounded claims to `insufficient_evidence`.

## 2. Hard Safety & Execution Guardrails

- **No arbitrary code/SQL/shell execution**: The model can only propose calls to 5 whitelisted AWAAZ tools validated by `ToolRegistry` ([registry.py](backend/app/tools/registry.py)).
- **Budgets & deduplication**: Bounded by `AGENT_MAX_ITERATIONS=6`, `AGENT_MAX_TOOL_CALLS=6`, `AGENT_TOKEN_BUDGET=6000`, `AGENT_TOOL_TIMEOUT_SECONDS=15.0`, and canonical argument signature deduplication.
- **Non-diagnostic boundary**: AWAAZ explains documents in simple language and includes an explicit non-diagnostic disclaimer in `en`, `hi`, and `hinglish`.
- **Voice safety**: Low-confidence transcripts and critical numbers/dates/dosages require explicit user confirmation before answering.
