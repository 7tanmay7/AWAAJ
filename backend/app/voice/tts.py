from __future__ import annotations

import base64
from typing import Protocol

import httpx

from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.voice import TTSResponse

logger = get_logger(__name__)


class TTSProvider(Protocol):
    provider_name: str
    mode: str
    supported_languages: list[str]

    async def synthesize(
        self, text: str, language: str = "en", speaking_rate: float = 0.95
    ) -> TTSResponse: ...


class GeminiTTSProvider:
    """Live multilingual speech synthesis using Gemini TTS."""

    def __init__(self, api_key: str, model: str = "gemini-3.8-flash-lite-tts") -> None:
        self.api_key = api_key
        self.model_name = model
        self.provider_name = "gemini_tts"
        self.mode = "live"
        self.supported_languages = ["en", "hi", "hinglish"]

    async def synthesize(
        self, text: str, language: str = "en", speaking_rate: float = 0.95
    ) -> TTSResponse:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent?key={self.api_key}"
        )
        pace_hint = (
            "Speak slowly and clearly."
            if speaking_rate < 0.9
            else ("Speak naturally and clearly." if speaking_rate <= 1.05 else "Speak briskly and clearly.")
        )
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": f"{pace_hint} Read aloud: {text}"}]}],
                        "generationConfig": {"responseModalities": ["AUDIO"]},
                    },
                )
                resp.raise_for_status()
                payload = resp.json()

            parts = payload.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            for p in parts:
                inline = p.get("inlineData")
                if isinstance(inline, dict) and inline.get("data"):
                    return TTSResponse(
                        audio_base64=str(inline["data"]),
                        mime_type=str(inline.get("mimeType", "audio/wav")),
                        provider=self.provider_name,
                        provider_mode="live",
                        use_browser_speech_fallback=False,
                    )
        except Exception as exc:
            logger.warning(
                "Gemini TTS failed; falling back to browser SpeechSynthesis",
                extra={"extra_data": {"error": str(exc)}},
            )
        return await LabelledFallbackTTSProvider().synthesize(text, language, speaking_rate)


class OpenAITTSProvider:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.provider_name = "openai_tts"
        self.mode = "live"
        self.supported_languages = ["en", "hi", "hinglish"]

    async def synthesize(
        self, text: str, language: str = "en", speaking_rate: float = 0.95
    ) -> TTSResponse:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/audio/speech",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": "gpt-4o-mini-tts",
                    "voice": "alloy",
                    "input": text,
                    "speed": speaking_rate,
                    "response_format": "mp3",
                },
            )
            resp.raise_for_status()
            encoded = base64.b64encode(resp.content).decode("ascii")
        return TTSResponse(
            audio_base64=encoded,
            mime_type="audio/mpeg",
            provider=self.provider_name,
            provider_mode="live",
            use_browser_speech_fallback=False,
        )


class ElevenLabsTTSProvider:
    def __init__(self, api_key: str, voice_id: str) -> None:
        self.api_key = api_key
        self.voice_id = voice_id
        self.provider_name = "elevenlabs"
        self.mode = "live"
        self.supported_languages = ["en", "hi"]

    async def synthesize(
        self, text: str, language: str = "en", speaking_rate: float = 0.95
    ) -> TTSResponse:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}",
                headers={"xi-api-key": self.api_key, "Accept": "audio/mpeg"},
                json={"text": text, "model_id": "eleven_multilingual_v2"},
            )
            resp.raise_for_status()
            encoded = base64.b64encode(resp.content).decode("ascii")
        return TTSResponse(
            audio_base64=encoded,
            mime_type="audio/mpeg",
            provider=self.provider_name,
            provider_mode="live",
            use_browser_speech_fallback=False,
        )


class LabelledFallbackTTSProvider:
    """Explicitly labelled fallback instructing the accessible frontend to use browser SpeechSynthesis."""

    def __init__(self) -> None:
        self.provider_name = "fallback_browser_speech"
        self.mode = "fallback_labelled"
        self.supported_languages = ["en", "hi", "hinglish"]

    async def synthesize(
        self, text: str, language: str = "en", speaking_rate: float = 0.95
    ) -> TTSResponse:
        return TTSResponse(
            audio_base64=None,
            mime_type="text/plain",
            provider=self.provider_name,
            provider_mode="fallback_labelled",
            use_browser_speech_fallback=True,
            warning="No cloud TTS API key configured; using browser Web Speech synthesis fallback.",
        )


def get_tts_provider(settings: Settings) -> TTSProvider:
    choice = settings.tts_provider
    if choice in ("auto", "gemini") and settings.gemini_api_key:
        return GeminiTTSProvider(settings.gemini_api_key, settings.gemini_tts_model)
    if choice in ("auto", "openai") and settings.openai_api_key:
        return OpenAITTSProvider(settings.openai_api_key)
    if choice in ("auto", "elevenlabs") and settings.elevenlabs_api_key:
        return ElevenLabsTTSProvider(settings.elevenlabs_api_key, settings.elevenlabs_voice_id)
    return LabelledFallbackTTSProvider()
