from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AgentBudgetExceededError, ToolExecutionError
from app.core.logging import get_logger
from app.rag.retriever import HybridRetriever
from app.schemas.agent import ToolCallRecord
from app.tools.awaaz_tools import (
    execute_generate_accessible_response,
    execute_inspect_document_page,
    execute_request_clarification,
    execute_retrieve_document_context,
    execute_search_verified_knowledge,
)
from app.tools.schemas import (
    GenerateAccessibleResponseInput,
    InspectDocumentPageInput,
    RequestClarificationInput,
    RetrieveDocumentContextInput,
    SearchVerifiedKnowledgeInput,
)

logger = get_logger(__name__)

ALLOWED_TOOLS: dict[str, type[BaseModel]] = {
    "retrieve_document_context": RetrieveDocumentContextInput,
    "inspect_document_page": InspectDocumentPageInput,
    "search_verified_knowledge": SearchVerifiedKnowledgeInput,
    "request_clarification": RequestClarificationInput,
    "generate_accessible_response": GenerateAccessibleResponseInput,
}


class ToolRegistry:
    """Validates schemas, enforces permissions/timeouts/budgets, and prevents duplicate calls."""

    def __init__(
        self,
        *,
        session: AsyncSession,
        user_id: str,
        retriever: HybridRetriever,
        max_calls: int = 6,
        timeout_seconds: float = 15.0,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.retriever = retriever
        self.max_calls = max_calls
        self.timeout_seconds = timeout_seconds
        self.calls_made = 0
        self.seen_signatures: set[str] = set()
        self.records: list[ToolCallRecord] = []

    def _signature(self, tool_name: str, validated_args: BaseModel) -> str:
        canonical = json.dumps(validated_args.model_dump(), sort_keys=True, ensure_ascii=False)
        return f"{tool_name}:{canonical}"

    async def call_tool(self, tool_name: str, raw_args: dict[str, Any]) -> dict[str, Any]:
        start = time.perf_counter()
        if tool_name not in ALLOWED_TOOLS:
            self.records.append(
                ToolCallRecord(
                    tool_name=tool_name,
                    arguments=raw_args,
                    status="blocked",
                    latency_ms=0.0,
                    summary="Disallowed tool name.",
                )
            )
            raise ToolExecutionError(f"Tool '{tool_name}' is not permitted.")

        if self.calls_made >= self.max_calls:
            raise AgentBudgetExceededError(f"Tool call budget ({self.max_calls}) exceeded.")

        schema_cls = ALLOWED_TOOLS[tool_name]
        try:
            validated = schema_cls.model_validate(raw_args)
        except Exception as exc:
            self.records.append(
                ToolCallRecord(
                    tool_name=tool_name,
                    arguments=raw_args,
                    status="error",
                    latency_ms=round((time.perf_counter() - start) * 1000, 2),
                    summary=f"Schema validation error: {exc}",
                )
            )
            raise ToolExecutionError(f"Invalid arguments for tool '{tool_name}': {exc}") from exc

        sig = self._signature(tool_name, validated)
        if sig in self.seen_signatures:
            elapsed = round((time.perf_counter() - start) * 1000, 2)
            self.records.append(
                ToolCallRecord(
                    tool_name=tool_name,
                    arguments=validated.model_dump(),
                    status="deduplicated",
                    latency_ms=elapsed,
                    summary="Skipped identical repeated tool call.",
                )
            )
            return {"deduplicated": True}

        self.seen_signatures.add(sig)
        self.calls_made += 1

        handlers: dict[str, Callable[[], Awaitable[dict[str, Any]]]] = {
            "retrieve_document_context": lambda: execute_retrieve_document_context(
                validated,  # type: ignore[arg-type]
                session=self.session,
                user_id=self.user_id,
                retriever=self.retriever,
            ),
            "inspect_document_page": lambda: execute_inspect_document_page(
                validated,  # type: ignore[arg-type]
                session=self.session,
                user_id=self.user_id,
                retriever=self.retriever,
            ),
            "search_verified_knowledge": lambda: execute_search_verified_knowledge(
                validated,  # type: ignore[arg-type]
            ),
            "request_clarification": lambda: execute_request_clarification(
                validated,  # type: ignore[arg-type]
            ),
            "generate_accessible_response": lambda: execute_generate_accessible_response(
                validated,  # type: ignore[arg-type]
            ),
        }

        try:
            result = await asyncio.wait_for(handlers[tool_name](), timeout=self.timeout_seconds)
            elapsed = round((time.perf_counter() - start) * 1000, 2)
            self.records.append(
                ToolCallRecord(
                    tool_name=tool_name,
                    arguments=validated.model_dump(),
                    status="success",
                    latency_ms=elapsed,
                    summary=f"Executed {tool_name} successfully.",
                )
            )
            logger.info(
                "Tool executed",
                extra={"extra_data": {"tool": tool_name, "latency_ms": elapsed}},
            )
            return result
        except Exception as exc:
            elapsed = round((time.perf_counter() - start) * 1000, 2)
            self.records.append(
                ToolCallRecord(
                    tool_name=tool_name,
                    arguments=validated.model_dump(),
                    status="error",
                    latency_ms=elapsed,
                    summary=f"Tool error: {exc}",
                )
            )
            raise
