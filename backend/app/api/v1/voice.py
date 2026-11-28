from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile

from app.api.deps import AppSettings, CurrentUserId
from app.schemas.voice import (
    LanguageDetectionRequest,
    LanguageDetectionResponse,
    STTResponse,
    TTSRequest,
    TTSResponse,
)
from app.voice.language import detect_language
from app.voice.stt import get_stt_provider
from app.voice.tts import get_tts_provider

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/detect-language", response_model=LanguageDetectionResponse)
async def detect_text_language(
    payload: LanguageDetectionRequest,
    _user_id: CurrentUserId,
) -> LanguageDetectionResponse:
    res = detect_language(payload.text)
    return LanguageDetectionResponse(
        language=res.language,  # type: ignore[arg-type]
        confidence=res.confidence,
        script_profile=res.script_profile,
    )


@router.post("/stt", response_model=STTResponse)
async def speech_to_text(
    _user_id: CurrentUserId,
    settings: AppSettings,
    audio: Annotated[UploadFile, File(...)],
    language_hint: Annotated[str, Form()] = "auto",
    fallback_text: Annotated[str | None, Form()] = None,
) -> STTResponse:
    audio_bytes = await audio.read()
    provider = get_stt_provider(settings)
    return await provider.transcribe(
        audio_bytes,
        filename=audio.filename or "recording.wav",
        language_hint=language_hint,
        fallback_text=fallback_text,
    )


@router.post("/tts", response_model=TTSResponse)
async def text_to_speech(
    payload: TTSRequest,
    _user_id: CurrentUserId,
    settings: AppSettings,
) -> TTSResponse:
    provider = get_tts_provider(settings)
    return await provider.synthesize(
        text=payload.text,
        language=payload.language,
        speaking_rate=payload.speaking_rate,
    )
