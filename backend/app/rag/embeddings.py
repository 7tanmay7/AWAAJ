from __future__ import annotations

import hashlib
import math
import re
from typing import Protocol

import httpx

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Cross-lingual concept anchors bridging English, Hindi (Devanagari), and Hinglish
CONCEPT_BRIDGE: dict[str, str] = {
    # Medicine & dosage
    "dawai": "concept_medicine",
    "dava": "concept_medicine",
    "dawaiya": "concept_medicine",
    "dawaiyan": "concept_medicine",
    "goli": "concept_medicine",
    "medicine": "concept_medicine",
    "medicines": "concept_medicine",
    "medication": "concept_medicine",
    "medications": "concept_medicine",
    "meds": "concept_medicine",
    "tab": "concept_medicine",
    "tablet": "concept_medicine",
    "tablets": "concept_medicine",
    "capsule": "concept_medicine",
    "cap": "concept_medicine",
    "syrup": "concept_medicine",
    "prescription": "concept_medicine",
    "drug": "concept_medicine",
    "take": "concept_timing",
    "दवा": "concept_medicine",
    "दवाई": "concept_medicine",
    "दवाइयाँ": "concept_medicine",
    "दवाइयां": "concept_medicine",
    "दवाएं": "concept_medicine",
    "गोली": "concept_medicine",
    # Timing & frequency
    "kab": "concept_timing",
    "kitni": "concept_timing",
    "baar": "concept_timing",
    "subah": "concept_morning",
    "morning": "concept_morning",
    "सुबह": "concept_morning",
    "raat": "concept_night",
    "night": "concept_night",
    "bedtime": "concept_night",
    "रात": "concept_night",
    "khana": "concept_food",
    "khane": "concept_food",
    "bhojan": "concept_food",
    "meal": "concept_food",
    "food": "concept_food",
    "खाना": "concept_food",
    "खाने": "concept_food",
    "भोजन": "concept_food",
    # Doctor & hospital
    "doctor": "concept_doctor",
    "daktar": "concept_doctor",
    "physician": "concept_doctor",
    "डॉक्टर": "concept_doctor",
    "hospital": "concept_hospital",
    "aspatal": "concept_hospital",
    "clinic": "concept_hospital",
    "अस्पताल": "concept_hospital",
    # Billing & payment
    "bill": "concept_billing",
    "kharcha": "concept_billing",
    "paisa": "concept_billing",
    "paise": "concept_billing",
    "rupaye": "concept_billing",
    "amount": "concept_billing",
    "charges": "concept_billing",
    "total": "concept_billing",
    "payment": "concept_billing",
    "due": "concept_billing",
    "balance": "concept_billing",
    "baki": "concept_billing",
    "baaki": "concept_billing",
    "शुल्क": "concept_billing",
    "बकाया": "concept_billing",
    "बिल": "concept_billing",
    "खर्च": "concept_billing",
    "रुपये": "concept_billing",
    "राशि": "concept_billing",
    "कुल": "concept_billing",
    # Follow-up & dates
    "tarikh": "concept_date",
    "date": "concept_date",
    "follow": "concept_followup",
    "followup": "concept_followup",
    "visit": "concept_followup",
    "dubara": "concept_followup",
    "agli": "concept_followup",
    "checkup": "concept_followup",
    "तारीख": "concept_date",
    "विजिट": "concept_followup",
    "अगली": "concept_followup",
    "दोबारा": "concept_followup",
    "जांच": "concept_test",
    "test": "concept_test",
    "lab": "concept_test",
    "report": "concept_test",
    "blood": "concept_blood",
    "khoon": "concept_blood",
    "खून": "concept_blood",
    "sugar": "concept_glucose",
    "शुगर": "concept_glucose",
    "glucose": "concept_glucose",
    "hba1c": "concept_glucose",
    "diagnosis": "concept_diagnosis",
    "bimari": "concept_diagnosis",
    "बीमारी": "concept_diagnosis",
    "emergency": "concept_warning",
    "warning": "concept_warning",
    "khatra": "concept_warning",
    "savdhani": "concept_warning",
    "चेतावनी": "concept_warning",
    "तुरंत": "concept_warning",
}

TOKEN_RE = re.compile(r"[A-Za-z0-9\u0900-\u097F]+")


def extract_multilingual_tokens(text: str) -> list[str]:
    """Tokenize English, Hindi (Devanagari), and Hinglish with cross-lingual concept expansion."""
    raw_tokens = [t.lower() for t in TOKEN_RE.findall(text)]
    expanded: list[str] = []
    for tok in raw_tokens:
        expanded.append(tok)
        if tok in CONCEPT_BRIDGE:
            expanded.append(CONCEPT_BRIDGE[tok])
    return expanded


class EmbeddingProvider(Protocol):
    provider_name: str
    model_name: str
    mode: str
    dim: int

    async def embed_texts(self, texts: list[str]) -> list[list[float]]: ...

    async def embed_query(self, text: str) -> list[float]: ...


class LocalMultilingualEmbeddingProvider:
    """Zero-dependency multilingual embedding combining word, concept-bridge, and char n-grams."""

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim
        self.provider_name = "local_multilingual"
        self.model_name = "multilingual-concept-ngram-384"
        self.mode = "local"

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = extract_multilingual_tokens(text)

        def add_feature(feat: str, weight: float) -> None:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign * weight

        for i, tok in enumerate(tokens):
            weight = 2.4 if tok.startswith("concept_") else 1.5
            add_feature(f"w:{tok}", weight)
            if i + 1 < len(tokens):
                add_feature(f"b:{tok}_{tokens[i + 1]}", 1.1)
            if len(tok) >= 3 and not tok.startswith("concept_"):
                for n in (3, 4):
                    for pos in range(0, max(1, len(tok) - n + 1)):
                        add_feature(f"c{n}:{tok[pos:pos+n]}", 0.45)

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0.0:
            return [round(v / norm, 6) for v in vec]
        return vec

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    async def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text)


class OpenAIEmbeddingProvider:
    def __init__(self, api_key: str, model: str = "text-embedding-3-small", dim: int = 384) -> None:
        self.api_key = api_key
        self.model_name = model
        self.dim = dim
        self.provider_name = "openai"
        self.mode = "live"

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/embeddings",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model_name, "input": texts, "dimensions": self.dim},
            )
            resp.raise_for_status()
            payload = resp.json()
            data = sorted(payload["data"], key=lambda d: d["index"])
            return [item["embedding"] for item in data]

    async def embed_query(self, text: str) -> list[float]:
        res = await self.embed_texts([text])
        return res[0]


class GeminiEmbeddingProvider:
    def __init__(self, api_key: str, model: str = "gemini-embedding-001", dim: int = 384) -> None:
        self.api_key = api_key
        self.model_name = model
        self.dim = dim
        self.provider_name = "gemini"
        self.mode = "live"

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:batchEmbedContents?key={self.api_key}"
        )
        requests = [
            {
                "model": f"models/{self.model_name}",
                "content": {"parts": [{"text": t}]},
                "outputDimensionality": self.dim,
            }
            for t in texts
        ]
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(url, json={"requests": requests})
                resp.raise_for_status()
                payload = resp.json()
                return [item["values"] for item in payload["embeddings"]]
        except Exception as exc:
            logger.warning(
                "Gemini embeddings failed; falling back to local multilingual embeddings",
                extra={"extra_data": {"error": str(exc)}},
            )
            return await LocalMultilingualEmbeddingProvider(dim=self.dim).embed_texts(texts)

    async def embed_query(self, text: str) -> list[float]:
        res = await self.embed_texts([text])
        return res[0]


def get_embedding_provider(settings: Settings) -> EmbeddingProvider:
    choice = settings.embedding_provider
    if choice in ("auto", "openai") and settings.openai_api_key:
        return OpenAIEmbeddingProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_embedding_model,
            dim=settings.embedding_dim,
        )
    if choice in ("auto", "gemini") and settings.gemini_api_key:
        return GeminiEmbeddingProvider(
            api_key=settings.gemini_api_key,
            model=settings.gemini_embedding_model,
            dim=settings.embedding_dim,
        )
    return LocalMultilingualEmbeddingProvider(dim=settings.embedding_dim)
