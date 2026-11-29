from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from typing import Any, Protocol, cast

import httpx

from app.core.config import Settings
from app.core.logging import get_logger
from app.rag.embeddings import extract_multilingual_tokens
from app.rag.reranker import RetrievedChunk
from app.schemas.agent import ActionStep

logger = get_logger(__name__)

SAFETY_DISCLAIMERS = {
    "en": "AWAAZ explains your document in simple words. It does not give medical diagnoses or replace your doctor or official instructions.",
    "hi": "AWAAZ आपके दस्तावेज़ को सरल भाषा में समझाता है। यह चिकित्सा निदान नहीं करता और न ही आपके डॉक्टर या आधिकारिक निर्देशों की जगह लेता है।",
    "hinglish": "AWAAZ aapke document ko simple bhasha mein samjhata hai. Yeh medical diagnosis nahi deta aur na hi doctor ya official instructions ki jagah leta hai.",
}

INSUFFICIENT_MESSAGES = {
    "en": "I could not find reliable information in your uploaded document to answer this question.",
    "hi": "आपके अपलोड किए गए दस्तावेज़ में इस प्रश्न का उत्तर देने के लिए पर्याप्त और विश्वसनीय जानकारी नहीं मिली।",
    "hinglish": "Aapke upload kiye gaye document mein is sawaal ka pakka jawaab nahi mila.",
}

_FALLBACK_GLOSS_RULES: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"\btwice daily\b|\bbd\b", re.IGNORECASE), "दिन में दो बार", "din mein do baar"),
    (re.compile(r"\bonce daily\b|\bod\b", re.IGNORECASE), "दिन में एक बार", "din mein ek baar"),
    (re.compile(r"\bthrice daily\b|\btds\b", re.IGNORECASE), "दिन में तीन बार", "din mein teen baar"),
    (re.compile(r"\bafter food\b|\bafter meal\b|\bpc\b", re.IGNORECASE), "खाने के बाद", "khane ke baad"),
    (re.compile(r"\bbefore breakfast\b|\bbefore food\b|\bac\b", re.IGNORECASE), "खाने से पहले", "khane se pehle"),
    (re.compile(r"\bmorning and night\b", re.IGNORECASE), "सुबह और रात", "subah aur raat"),
    (re.compile(r"\bnight\b|\bbedtime\b|\bhs\b", re.IGNORECASE), "रात को सोते समय", "raat ko sote samay"),
    (re.compile(r"\bbalance due\b|\bamount due\b", re.IGNORECASE), "बकाया राशि", "baaki payment"),
    (re.compile(r"\bfollow-?up\b", re.IGNORECASE), "अगली डॉक्टर विजिट", "agli doctor visit"),
]


def _localize_fallback_point(line: str, language: str) -> str:
    if language == "en":
        return line
    hints: list[str] = []
    for pattern, hi_gloss, hinglish_gloss in _FALLBACK_GLOSS_RULES:
        if pattern.search(line):
            gloss = hi_gloss if language == "hi" else hinglish_gloss
            if gloss not in hints:
                hints.append(gloss)
    if not hints:
        return line
    label = "अर्थ" if language == "hi" else "Matlab"
    return f"{line} — [{label}: {', '.join(hints)}]"


@dataclass
class LLMGenerationResult:
    response_type: str
    summary: str
    simple_points: list[str]
    action_steps: list[ActionStep]
    spoken_text: str
    uncertainty_note: str | None
    cited_chunk_ids: list[str]
    cited_knowledge_ids: list[str]
    provider_name: str
    model_name: str
    provider_mode: str
    tokens_used: int
    estimated_cost_usd: float


class LLMProvider(Protocol):
    provider_name: str
    model_name: str
    mode: str

    async def generate_explanation(
        self,
        *,
        question: str,
        language: str,
        evidence_chunks: list[RetrievedChunk],
        knowledge_items: list[dict[str, Any]],
        conversation_history: list[dict[str, str]],
        conflict_note: str | None = None,
    ) -> LLMGenerationResult: ...


def _build_grounded_prompt(
    *,
    question: str,
    language: str,
    evidence_chunks: list[RetrievedChunk],
    knowledge_items: list[dict[str, Any]],
    conversation_history: list[dict[str, str]],
    conflict_note: str | None,
) -> str:
    lang_label = {
        "en": "Simple English",
        "hi": "Simple Hindi (Devanagari)",
        "hinglish": "Simple Hinglish (Roman Hindi + English)",
    }.get(language, "Simple English")
    evidence_block = "\n\n".join(
        f"[CHUNK_ID={c.chunk_id} | DOC={c.document_title} | PAGE={c.page_number} | SECTION={c.section_title}]\n{c.content}"
        for c in evidence_chunks
    )
    kb_block = (
        "\n".join(f"[KB_ID={k['id']} | TERM={k['term']}]\n{k['explanation']}" for k in knowledge_items)
        or "None"
    )
    hist_block = (
        "\n".join(f"{m['role'].upper()}: {m['content'][:250]}" for m in conversation_history[-4:])
        or "None"
    )

    return (
        f"You are AWAAZ, an accessibility companion helping elderly users and people with limited digital literacy understand documents.\n"
        f"Target Response Language: {lang_label}\n"
        f"Rules:\n"
        f"1. ONLY state facts directly supported by the Document Evidence or Verified Knowledge below. Never invent dates, dosages, prices, or medical advice.\n"
        f"2. If the evidence does not answer the question, set response_type='insufficient_evidence'.\n"
        f"3. Keep explanations short, warm, clear, numbered, and easy to read aloud.\n"
        f"4. Return STRICT JSON matching keys: response_type ('explanation'|'insufficient_evidence'), summary (str), simple_points (list[str]), action_steps (list of {{step_number, instruction, emphasis}}), spoken_text (str), uncertainty_note (str|null), cited_chunk_ids (list[str]), cited_knowledge_ids (list[str]).\n\n"
        f"Recent Conversation:\n{hist_block}\n\n"
        f"Conflict Warning: {conflict_note or 'None'}\n\n"
        f"Document Evidence:\n{evidence_block}\n\n"
        f"Verified Reference Knowledge:\n{kb_block}\n\n"
        f"User Question: {question}"
    )


def _parse_llm_json(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
    return cast(dict[str, Any], json.loads(cleaned))


async def _post_with_retry(
    client: httpx.AsyncClient,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    json_body: dict[str, Any],
    retries: int = 2,
) -> dict[str, Any]:
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = await client.post(url, headers=headers, json=json_body)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                await asyncio.sleep(0.6 * (attempt + 1))
                continue
            resp.raise_for_status()
            return cast(dict[str, Any], resp.json())
        except Exception as exc:
            last_exc = exc
            if attempt < retries:
                await asyncio.sleep(0.5 * (attempt + 1))
                continue
            raise
    raise RuntimeError(str(last_exc))


def _normalize_parsed_result(
    parsed: dict[str, Any],
    provider_name: str,
    model_name: str,
    mode: str,
    tokens: int,
    cost: float,
) -> LLMGenerationResult:
    raw_steps = parsed.get("action_steps") or []
    steps: list[ActionStep] = []
    for i, s in enumerate(raw_steps, start=1):
        if isinstance(s, dict):
            emp = s.get("emphasis", "normal")
            if emp not in ("normal", "important", "warning"):
                emp = "normal"
            steps.append(
                ActionStep(
                    step_number=int(s.get("step_number", i)),
                    instruction=str(s.get("instruction", "")).strip() or "Review the cited page.",
                    emphasis=emp,
                )
            )
        else:
            steps.append(ActionStep(step_number=i, instruction=str(s), emphasis="normal"))

    return LLMGenerationResult(
        response_type=parsed.get("response_type", "explanation"),
        summary=str(parsed.get("summary", "")).strip() or "Here is what your document states.",
        simple_points=[str(p).strip() for p in (parsed.get("simple_points") or []) if str(p).strip()],
        action_steps=steps,
        spoken_text=str(parsed.get("spoken_text", "")).strip()
        or str(parsed.get("summary", "")).strip(),
        uncertainty_note=parsed.get("uncertainty_note"),
        cited_chunk_ids=[str(x) for x in (parsed.get("cited_chunk_ids") or [])],
        cited_knowledge_ids=[str(x) for x in (parsed.get("cited_knowledge_ids") or [])],
        provider_name=provider_name,
        model_name=model_name,
        provider_mode=mode,
        tokens_used=tokens,
        estimated_cost_usd=cost,
    )


class OpenAILLMProvider:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self.api_key = api_key
        self.model_name = model
        self.provider_name = "openai"
        self.mode = "live"

    async def generate_explanation(
        self,
        *,
        question: str,
        language: str,
        evidence_chunks: list[RetrievedChunk],
        knowledge_items: list[dict[str, Any]],
        conversation_history: list[dict[str, str]],
        conflict_note: str | None = None,
    ) -> LLMGenerationResult:
        prompt = _build_grounded_prompt(
            question=question,
            language=language,
            evidence_chunks=evidence_chunks,
            knowledge_items=knowledge_items,
            conversation_history=conversation_history,
            conflict_note=conflict_note,
        )
        async with httpx.AsyncClient(timeout=25.0) as client:
            payload = await _post_with_retry(
                client,
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json_body={
                    "model": self.model_name,
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {
                            "role": "system",
                            "content": "You produce strict JSON grounded solely in provided evidence.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                },
            )
        content = payload["choices"][0]["message"]["content"]
        parsed = _parse_llm_json(content)
        usage = payload.get("usage", {})
        tokens = int(usage.get("total_tokens", 0))
        cost = round(tokens * 0.0000004, 6)
        return _normalize_parsed_result(parsed, self.provider_name, self.model_name, "live", tokens, cost)


class AnthropicLLMProvider:
    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-latest") -> None:
        self.api_key = api_key
        self.model_name = model
        self.provider_name = "anthropic"
        self.mode = "live"

    async def generate_explanation(
        self,
        *,
        question: str,
        language: str,
        evidence_chunks: list[RetrievedChunk],
        knowledge_items: list[dict[str, Any]],
        conversation_history: list[dict[str, str]],
        conflict_note: str | None = None,
    ) -> LLMGenerationResult:
        prompt = _build_grounded_prompt(
            question=question,
            language=language,
            evidence_chunks=evidence_chunks,
            knowledge_items=knowledge_items,
            conversation_history=conversation_history,
            conflict_note=conflict_note,
        )
        async with httpx.AsyncClient(timeout=25.0) as client:
            payload = await _post_with_retry(
                client,
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json_body={
                    "model": self.model_name,
                    "max_tokens": 900,
                    "temperature": 0.1,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
        text = payload["content"][0]["text"]
        parsed = _parse_llm_json(text)
        usage = payload.get("usage", {})
        tokens = int(usage.get("input_tokens", 0)) + int(usage.get("output_tokens", 0))
        cost = round(tokens * 0.000003, 6)
        return _normalize_parsed_result(parsed, self.provider_name, self.model_name, "live", tokens, cost)


class GeminiLLMProvider:
    def __init__(self, api_key: str, model: str = "gemini-3.5-flash-lite") -> None:
        self.api_key = api_key
        self.model_name = model
        self.provider_name = "gemini"
        self.mode = "live"

    async def generate_explanation(
        self,
        *,
        question: str,
        language: str,
        evidence_chunks: list[RetrievedChunk],
        knowledge_items: list[dict[str, Any]],
        conversation_history: list[dict[str, str]],
        conflict_note: str | None = None,
    ) -> LLMGenerationResult:
        prompt = _build_grounded_prompt(
            question=question,
            language=language,
            evidence_chunks=evidence_chunks,
            knowledge_items=knowledge_items,
            conversation_history=conversation_history,
            conflict_note=conflict_note,
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent?key={self.api_key}"
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                payload = await _post_with_retry(
                    client,
                    url,
                    json_body={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "temperature": 0.1,
                            "responseMimeType": "application/json",
                        },
                    },
                )
            text = payload["candidates"][0]["content"]["parts"][0]["text"]
            parsed = _parse_llm_json(text)
            meta = payload.get("usageMetadata", {})
            tokens = int(meta.get("totalTokenCount", 0))
            cost = round(tokens * 0.00000015, 6)
            return _normalize_parsed_result(
                parsed, self.provider_name, self.model_name, "live", tokens, cost
            )
        except Exception as exc:
            logger.warning(
                "Gemini LLM call failed; falling back to grounded extractive provider",
                extra={"extra_data": {"error": str(exc)}},
            )
            fallback = await FallbackExtractiveLLMProvider().generate_explanation(
                question=question,
                language=language,
                evidence_chunks=evidence_chunks,
                knowledge_items=knowledge_items,
                conversation_history=conversation_history,
                conflict_note=conflict_note,
            )
            return LLMGenerationResult(
                response_type=fallback.response_type,
                summary=fallback.summary,
                simple_points=fallback.simple_points,
                action_steps=fallback.action_steps,
                spoken_text=fallback.spoken_text,
                uncertainty_note=(
                    (fallback.uncertainty_note + " " if fallback.uncertainty_note else "")
                    + "(Live Gemini unavailable; answered using grounded extractive fallback.)"
                ),
                cited_chunk_ids=fallback.cited_chunk_ids,
                cited_knowledge_ids=fallback.cited_knowledge_ids,
                provider_name="gemini->fallback",
                model_name=fallback.model_name,
                provider_mode="fallback_extractive",
                tokens_used=fallback.tokens_used,
                estimated_cost_usd=0.0,
            )


STOPWORDS = {
    "what", "when", "where", "who", "whom", "which", "why", "how", "is", "are", "was", "were",
    "am", "be", "been", "do", "does", "did", "can", "could", "should", "would", "will", "shall",
    "my", "your", "our", "their", "his", "her", "its", "the", "a", "an", "and", "or", "in", "on",
    "at", "to", "for", "of", "from", "with", "by", "about", "this", "that", "these", "those",
    "i", "me", "you", "we", "they", "it", "please", "tell", "explain", "give", "show",
    "kya", "hai", "hain", "ko", "ki", "ka", "ke", "mein", "se", "par", "aur", "mujhe",
    "mera", "meri", "mere", "aap", "ye", "yeh", "kab", "kitna", "kitni", "batao", "samjhao",
    "leni", "lena", "lene", "dena", "deni", "dene", "baki", "baaki", "abhi", "karo", "karna",
    "karni", "hoga", "chahiye", "milega", "wala", "wali", "kaise", "kyun", "kahan", "kaun",
    "क्या", "है", "हैं", "को", "की", "का", "के", "में", "से", "पर", "और", "मुझे", "मेरा", "मेरी", "किस", "कब",
}


class FallbackExtractiveLLMProvider:
    """Deterministic grounded synthesis fallback when no external LLM API key is configured."""

    def __init__(self) -> None:
        self.provider_name = "fallback"
        self.model_name = "grounded-extractive-v1"
        self.mode = "fallback_extractive"

    async def generate_explanation(
        self,
        *,
        question: str,
        language: str,
        evidence_chunks: list[RetrievedChunk],
        knowledge_items: list[dict[str, Any]],
        conversation_history: list[dict[str, str]],
        conflict_note: str | None = None,
    ) -> LLMGenerationResult:
        raw_q_tokens = set(extract_multilingual_tokens(question))
        q_tokens = {t for t in raw_q_tokens if t not in STOPWORDS} or raw_q_tokens

        scored_lines: list[tuple[float, int, str, RetrievedChunk]] = []
        union_chunk_tokens: set[str] = set()
        for chunk in evidence_chunks[:5]:
            if chunk.combined_score < 0.14 and chunk.keyword_score == 0.0:
                continue
            chunk_tokens = {
                t
                for t in extract_multilingual_tokens(f"{chunk.section_title} {chunk.content}")
                if t not in STOPWORDS
            }
            union_chunk_tokens.update(chunk_tokens)
            section_tokens = {
                t for t in extract_multilingual_tokens(chunk.section_title) if t not in STOPWORDS
            }
            for raw_line in chunk.content.split("\n"):
                line = raw_line.strip(" -•*\t")
                if len(line) < 6:
                    continue
                line_tokens = {t for t in extract_multilingual_tokens(line) if t not in STOPWORDS}
                overlap = len(q_tokens & (line_tokens | section_tokens))
                bonus = 0.25 if (overlap > 0 and re.search(r"\d", line)) else 0.0
                score = (overlap * 1.5) + bonus + chunk.combined_score
                scored_lines.append((score, overlap, line, chunk))

        union_cov = len(q_tokens & union_chunk_tokens) / max(1, len(q_tokens))
        max_overlap = max((ov for _, ov, _, _ in scored_lines), default=0)
        max_vec = max((c.vector_score for c in evidence_chunks), default=0.0)
        low_coverage = len(q_tokens) >= 4 and union_cov < 0.30
        if not scored_lines or low_coverage or (max_overlap == 0 and max_vec < 0.45):
            return LLMGenerationResult(
                response_type="insufficient_evidence",
                summary=INSUFFICIENT_MESSAGES.get(language, INSUFFICIENT_MESSAGES["en"]),
                simple_points=[],
                action_steps=[],
                spoken_text=INSUFFICIENT_MESSAGES.get(language, INSUFFICIENT_MESSAGES["en"]),
                uncertainty_note="No matching passage was found in the active document.",
                cited_chunk_ids=[],
                cited_knowledge_ids=[],
                provider_name=self.provider_name,
                model_name=self.model_name,
                provider_mode="fallback_extractive",
                tokens_used=max(20, len(question.split()) * 2),
                estimated_cost_usd=0.0,
            )

        scored_lines.sort(key=lambda x: x[0], reverse=True)
        chosen_points: list[str] = []
        cited_ids: list[str] = []
        seen_lines: set[str] = set()

        for _score, ov, line, chunk in scored_lines:
            if max_overlap > 0 and ov == 0 and len(chosen_points) >= 1:
                continue
            norm = line.lower()
            if norm in seen_lines:
                continue
            seen_lines.add(norm)
            chosen_points.append(f"{_localize_fallback_point(line, language)} (Page {chunk.page_number})")
            if chunk.chunk_id not in cited_ids:
                cited_ids.append(chunk.chunk_id)
            if len(chosen_points) >= 4:
                break

        if not chosen_points:
            top = evidence_chunks[0]
            chosen_points = [f"{top.content[:220]} (Page {top.page_number})"]
            cited_ids = [top.chunk_id]

        kb_ids: list[str] = []
        for kb in knowledge_items[:2]:
            kb_ids.append(kb["id"])
            chosen_points.append(f"Reference ({kb['term']}): {kb['explanation']}")

        top_doc = evidence_chunks[0].document_title
        if language == "hi":
            summary = f"दस्तावेज़ \"{top_doc}\" में आपके सवाल से जुड़ी मुख्य बातें नीचे दी गई हैं:"
            step1 = "ऊपर दिए गए पेज नंबर और मुख्य बिंदुओं को ध्यान से देखें।"
            step2 = "दवा, तारीख या राशि को मूल पर्ची से मिलाकर कन्फर्म करें।"
        elif language == "hinglish":
            summary = f"Aapke document \"{top_doc}\" ke hisaab se zaroori baatein neeche di gayi hain:"
            step1 = "Upar diye gaye page number aur points ko dhyan se padhein."
            step2 = "Kisi bhi dawai, date ya bill amount ko original paper se check karein."
        else:
            summary = f"Based on \"{top_doc}\", here is what your document states:"
            step1 = "Review the cited page numbers above for the exact wording."
            step2 = "Confirm dates, amounts, or dosages with your doctor or clinic desk if anything looks unclear."

        steps = [
            ActionStep(step_number=1, instruction=step1, emphasis="normal"),
            ActionStep(step_number=2, instruction=step2, emphasis="important"),
        ]
        if conflict_note:
            steps.append(ActionStep(step_number=3, instruction=conflict_note, emphasis="warning"))

        spoken = summary + " " + " ".join(chosen_points[:3])
        tokens_est = sum(len(p.split()) for p in chosen_points) + len(question.split()) + 40
        return LLMGenerationResult(
            response_type="explanation",
            summary=summary,
            simple_points=chosen_points,
            action_steps=steps,
            spoken_text=spoken,
            uncertainty_note=conflict_note,
            cited_chunk_ids=cited_ids,
            cited_knowledge_ids=kb_ids,
            provider_name=self.provider_name,
            model_name=self.model_name,
            provider_mode="fallback_extractive",
            tokens_used=tokens_est,
            estimated_cost_usd=0.0,
        )


def get_llm_provider(settings: Settings) -> LLMProvider:
    choice = settings.llm_provider
    if choice in ("auto", "openai") and settings.openai_api_key:
        return OpenAILLMProvider(settings.openai_api_key, settings.openai_model)
    if choice in ("auto", "anthropic") and settings.anthropic_api_key:
        return AnthropicLLMProvider(settings.anthropic_api_key, settings.anthropic_model)
    if choice in ("auto", "gemini") and settings.gemini_api_key:
        return GeminiLLMProvider(settings.gemini_api_key, settings.gemini_model)
    return FallbackExtractiveLLMProvider()
