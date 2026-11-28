from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class EvaluationCaseResult(BaseModel):
    case_id: str
    category: str
    language: str
    passed: bool
    retrieval_precision: float
    retrieval_recall: float
    groundedness_score: float
    citation_accuracy: float
    abstained_correctly: bool | None = None
    language_match: bool
    latency_ms: float
    tool_calls_count: int
    tool_failures: int
    total_tokens: int
    estimated_cost_usd: float
    isolation_passed: bool = True
    notes: str = ""


class EvaluationSummary(BaseModel):
    total_cases: int
    passed_cases: int
    pass_rate: float
    avg_retrieval_precision: float
    avg_retrieval_recall: float
    avg_groundedness: float
    avg_citation_accuracy: float
    correct_abstention_rate: float
    language_id_accuracy: float
    avg_latency_ms: float
    total_tokens: int
    total_estimated_cost_usd: float
    total_tool_calls: int
    tool_failure_rate: float
    cross_user_isolation_passed: bool
    stt_sample_wer: float | None = None


class EvaluationReportResponse(BaseModel):
    summary: EvaluationSummary
    cases: list[EvaluationCaseResult] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
