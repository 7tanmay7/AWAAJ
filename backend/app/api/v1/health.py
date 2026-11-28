from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import AppSettings, DBSession
from app.providers.llm import get_llm_provider
from app.rag.embeddings import get_embedding_provider
from app.schemas.common import HealthResponse, ProviderCapability
from app.voice.stt import get_stt_provider
from app.voice.tts import get_tts_provider

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(session: DBSession, settings: AppSettings) -> HealthResponse:
    dialect = session.bind.dialect.name if session.bind is not None else "unknown"
    llm = get_llm_provider(settings)
    emb = get_embedding_provider(settings)
    stt = get_stt_provider(settings)
    tts = get_tts_provider(settings)

    return HealthResponse(
        status="ok",
        app=settings.awaaz_app_name,
        database_dialect=dialect,
        modules_enabled=["understand"],
        modules_planned=["express", "navigate"],
        providers={
            "llm": ProviderCapability(
                provider=llm.provider_name,
                model=llm.model_name,
                mode="live" if llm.mode == "live" else "fallback_labelled",
                supported_languages=["en", "hi", "hinglish"],
                notes="" if llm.mode == "live" else "No LLM API key configured; using grounded extractive fallback.",
            ),
            "embeddings": ProviderCapability(
                provider=emb.provider_name,
                model=emb.model_name,
                mode="live" if emb.mode == "live" else "local",
                supported_languages=["en", "hi", "hinglish"],
            ),
            "stt": ProviderCapability(
                provider=stt.provider_name,
                mode="live" if stt.mode == "live" else "fallback_labelled",
                supported_languages=stt.supported_languages,
                notes="" if stt.mode == "live" else "Server STT in labelled fallback mode; browser Web Speech supported.",
            ),
            "tts": ProviderCapability(
                provider=tts.provider_name,
                mode="live" if tts.mode == "live" else "fallback_labelled",
                supported_languages=tts.supported_languages,
                notes="" if tts.mode == "live" else "Server TTS in labelled fallback mode; browser SpeechSynthesis supported.",
            ),
        },
    )
