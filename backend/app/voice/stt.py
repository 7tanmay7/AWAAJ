from __future__ import annotations

import base64
import io
import math
import re
import struct
import wave
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import Settings
from app.core.exceptions import ValidationError
from app.core.logging import get_logger
from app.schemas.voice import STTResponse, UncertainSpan
from app.voice.language import detect_language

logger = get_logger(__name__)

CRITICAL_NUMBER_RE = re.compile(r"\b\d+(?:[./:-]\d+)*\b")
DOSAGE_UNIT_RE = re.compile(r"\b(\d+)\s*(mg|ml|mcg|g|iu|tablets?|tabs?)\b", re.IGNORECASE)
FILLER_WORD_RE = re.compile(
    r"(?i)(?:^|\s)(u+m+|u+h+|e+r+m*|a+h+|h+m+m*|you know|i mean|basically|actually)(?=[,\s.!?]|$)"
)
STUTTER_WORD_RE = re.compile(r"\b([A-Za-z]+)\s+\1\b", re.IGNORECASE)


def clean_speech_transcript(raw_text: str) -> tuple[str, list[str]]:
    """Wispr-Flow-style transcript cleanup: removes filler words and stutters without altering numbers/dates."""
    if not raw_text or not raw_text.strip():
        return "", []
    removed: list[str] = []

    def _collect_filler(match: re.Match[str]) -> str:
        tok = match.group(1).strip()
        if tok:
            removed.append(tok)
        return " "

    cleaned = FILLER_WORD_RE.sub(_collect_filler, raw_text)
    cleaned = STUTTER_WORD_RE.sub(r"\1", cleaned)
    cleaned = re.sub(r"\s*,\s*,+", ", ", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,")
    if cleaned and cleaned[0].isalpha():
        cleaned = cleaned[0].upper() + cleaned[1:]
    return cleaned, removed


@dataclass
class AudioDiagnostics:
    duration_seconds: float
    rms_energy: float
    is_silent: bool
    is_noisy_or_clipped: bool


def inspect_wav_audio(audio_bytes: bytes) -> AudioDiagnostics | None:
    """Inspect PCM WAV bytes for silence, very short speech, or clipping noise."""
    if len(audio_bytes) < 44 or not audio_bytes.startswith(b"RIFF"):
        return None
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate() or 16000
            width = wf.getsampwidth()
            channels = wf.getnchannels() or 1
            duration = frames / float(rate)
            raw = wf.readframes(frames)
            if width != 2 or not raw:
                return AudioDiagnostics(duration, 0.0, duration < 0.25, False)
            count = len(raw) // 2
            samples = struct.unpack(f"<{count}h", raw)
            if channels > 1:
                samples = samples[::channels]
            sq_sum = sum(s * s for s in samples)
            rms = math.sqrt(sq_sum / max(1, len(samples))) / 32768.0
            clipped = sum(1 for s in samples if abs(s) >= 32700) / max(1, len(samples))
            return AudioDiagnostics(
                duration_seconds=round(duration, 2),
                rms_energy=round(rms, 4),
                is_silent=(rms < 0.004 or duration < 0.25),
                is_noisy_or_clipped=(clipped > 0.08),
            )
    except Exception:
        return None


def analyze_transcript_quality(
    transcript: str,
    base_confidence: float,
    diagnostics: AudioDiagnostics | None = None,
) -> tuple[float, bool, str | None, list[UncertainSpan]]:
    """Flag low-confidence transcripts or critical dates/numbers/dosages for confirmation."""
    spans: list[UncertainSpan] = []
    conf = base_confidence
    reasons: list[str] = []

    if diagnostics:
        if diagnostics.is_silent:
            conf = min(conf, 0.2)
            reasons.append(
                "Audio appeared silent or too short; please speak closer to the mic or type."
            )
        elif diagnostics.is_noisy_or_clipped:
            conf = min(conf, 0.62)
            reasons.append("Background noise or audio clipping detected.")

    for match in CRITICAL_NUMBER_RE.finditer(transcript):
        val = match.group(0)
        if conf < 0.85 or len(val) >= 4:
            spans.append(
                UncertainSpan(
                    text=val,
                    kind="date" if ("/" in val or "-" in val) else "number",
                    reason="Critical number/date in spoken query; please verify before acting.",
                )
            )

    for match in DOSAGE_UNIT_RE.finditer(transcript):
        spans.append(
            UncertainSpan(
                text=match.group(0),
                kind="dosage",
                reason="Medication dosage mentioned; please verify exact number.",
            )
        )

    needs_confirmation = conf < 0.78 or (conf < 0.88 and len(spans) > 0)
    if needs_confirmation and not reasons:
        if spans:
            reasons.append("Please confirm the recognized numbers, dates, or dosages in your question.")
        else:
            reasons.append("Speech confidence is moderate; please confirm the transcript.")

    return round(conf, 3), needs_confirmation, " ".join(reasons) if reasons else None, spans


class STTProvider(Protocol):
    provider_name: str
    mode: str
    supported_languages: list[str]

    async def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: str = "auto",
        fallback_text: str | None = None,
    ) -> STTResponse: ...


class GeminiSTTProvider:
    """Wispr-Flow-style multimodal transcription & filler cleanup via Gemini Transcribe."""

    def __init__(self, api_key: str, model: str = "gemini-3.5-transcribe") -> None:
        self.api_key = api_key
        self.model_name = model
        self.provider_name = "gemini_transcribe"
        self.mode = "live"
        self.supported_languages = ["en", "hi", "hinglish"]

    async def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: str = "auto",
        fallback_text: str | None = None,
    ) -> STTResponse:
        if len(audio_bytes) > 15 * 1024 * 1024:
            raise ValidationError("Audio upload exceeds 15 MB limit.")

        diag = inspect_wav_audio(audio_bytes)
        if diag and diag.is_silent and not fallback_text:
            return STTResponse(
                transcript="",
                raw_transcript="",
                language=language_hint if language_hint in ("en", "hi", "hinglish") else "en",  # type: ignore[arg-type]
                confidence=0.12,
                needs_confirmation=True,
                confirmation_reason="No speech detected (silence or very short recording). Please speak again or type below.",
                provider=self.provider_name,
                provider_mode="live",
                warning="Recording was silent.",
            )

        b64 = base64.b64encode(audio_bytes).decode("ascii")
        prompt = (
            "Transcribe the spoken audio accurately in English, Hindi (Devanagari or natural Hinglish), or mixed Hinglish. "
            "Remove hesitation fillers like umm, uhh, err, and repeated stutters, while preserving EVERY number, date, dosage, and name verbatim. "
            "If the audio has no clear speech, return EMPTY."
        )
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent?key={self.api_key}"
        )
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    url,
                    json={
                        "contents": [
                            {
                                "parts": [
                                    {"text": prompt},
                                    {"inline_data": {"mime_type": "audio/wav", "data": b64}},
                                ]
                            }
                        ]
                    },
                )
                resp.raise_for_status()
                payload = resp.json()

            parts = payload.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            raw_text = ""
            refined_text = ""
            for p in parts:
                if "audioTranscription" in p and isinstance(p["audioTranscription"], dict):
                    raw_text = str(p["audioTranscription"].get("text", "")).strip()
                if "text" in p:
                    refined_text = str(p["text"]).strip()

            chosen_raw = raw_text or refined_text or (fallback_text or "").strip()
            if chosen_raw.upper() == "EMPTY":
                chosen_raw = ""
            cleaned, removed = clean_speech_transcript(refined_text or chosen_raw)
            if not cleaned and fallback_text:
                cleaned, removed = clean_speech_transcript(fallback_text)

            lang_res = detect_language(cleaned)
            base_conf = 0.87 if cleaned else 0.15
            conf, needs_conf, reason, spans = analyze_transcript_quality(cleaned, base_conf, diag)
            return STTResponse(
                transcript=cleaned,
                raw_transcript=chosen_raw or None,
                filler_words_removed=removed,
                language=lang_res.language,  # type: ignore[arg-type]
                confidence=conf,
                needs_confirmation=needs_conf,
                confirmation_reason=reason,
                uncertain_spans=spans,
                provider=self.provider_name,
                provider_mode="live",
            )
        except Exception as exc:
            logger.warning(
                "Gemini STT failed; using labelled fallback",
                extra={"extra_data": {"error": str(exc)}},
            )
            return await LabelledFallbackSTTProvider().transcribe(
                audio_bytes, filename, language_hint, fallback_text
            )


class OpenAISTTProvider:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.provider_name = "openai_whisper"
        self.mode = "live"
        self.supported_languages = ["en", "hi", "hinglish"]

    async def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: str = "auto",
        fallback_text: str | None = None,
    ) -> STTResponse:
        diag = inspect_wav_audio(audio_bytes)
        if diag and diag.is_silent:
            return STTResponse(
                transcript="",
                raw_transcript="",
                language="en",
                confidence=0.1,
                needs_confirmation=True,
                confirmation_reason="No speech detected (silence or very short recording).",
                provider=self.provider_name,
                provider_mode="live",
                warning="Recording was silent.",
            )

        data: dict[str, str] = {"model": "whisper-1", "response_format": "verbose_json"}
        if language_hint in ("en", "hi"):
            data["language"] = language_hint
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                data=data,
                files={"file": (filename, audio_bytes, "audio/wav")},
            )
            resp.raise_for_status()
            payload = resp.json()

        raw_text = str(payload.get("text", "")).strip()
        cleaned, removed = clean_speech_transcript(raw_text)
        lang_res = detect_language(cleaned)
        base_conf = 0.86 if cleaned else 0.2
        conf, needs_conf, reason, spans = analyze_transcript_quality(cleaned, base_conf, diag)
        return STTResponse(
            transcript=cleaned,
            raw_transcript=raw_text,
            filler_words_removed=removed,
            language=lang_res.language,  # type: ignore[arg-type]
            confidence=conf,
            needs_confirmation=needs_conf,
            confirmation_reason=reason,
            uncertain_spans=spans,
            provider=self.provider_name,
            provider_mode="live",
        )


class DeepgramSTTProvider:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.provider_name = "deepgram_nova2"
        self.mode = "live"
        self.supported_languages = ["en", "hi"]

    async def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: str = "auto",
        fallback_text: str | None = None,
    ) -> STTResponse:
        diag = inspect_wav_audio(audio_bytes)
        params = {"model": "nova-2", "smart_format": "true"}
        params["language"] = "hi" if language_hint == "hi" else "en-IN"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.deepgram.com/v1/listen",
                params=params,
                headers={"Authorization": f"Token {self.api_key}", "Content-Type": "audio/wav"},
                content=audio_bytes,
            )
            resp.raise_for_status()
            payload = resp.json()

        alt = payload["results"]["channels"][0]["alternatives"][0]
        raw_text = str(alt.get("transcript", "")).strip()
        cleaned, removed = clean_speech_transcript(raw_text)
        raw_conf = float(alt.get("confidence", 0.75))
        lang_res = detect_language(cleaned)
        conf, needs_conf, reason, spans = analyze_transcript_quality(cleaned, raw_conf, diag)
        return STTResponse(
            transcript=cleaned,
            raw_transcript=raw_text,
            filler_words_removed=removed,
            language=lang_res.language,  # type: ignore[arg-type]
            confidence=conf,
            needs_confirmation=needs_conf,
            confirmation_reason=reason,
            uncertain_spans=spans,
            provider=self.provider_name,
            provider_mode="live",
        )


class LabelledFallbackSTTProvider:
    """Explicitly labelled offline STT fallback with Wispr-style transcript cleanup."""

    def __init__(self) -> None:
        self.provider_name = "fallback_labelled_stt"
        self.mode = "fallback_labelled"
        self.supported_languages = ["en", "hi", "hinglish"]

    async def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: str = "auto",
        fallback_text: str | None = None,
    ) -> STTResponse:
        if len(audio_bytes) > 15 * 1024 * 1024:
            raise ValidationError("Audio upload exceeds 15 MB limit.")

        diag = inspect_wav_audio(audio_bytes)
        if diag and diag.is_silent and not fallback_text:
            return STTResponse(
                transcript="",
                raw_transcript="",
                language=language_hint if language_hint in ("en", "hi", "hinglish") else "en",  # type: ignore[arg-type]
                confidence=0.15,
                needs_confirmation=True,
                confirmation_reason="Audio appears silent or too short. Please try speaking again or type your question.",
                provider=self.provider_name,
                provider_mode="fallback_labelled",
                warning="Silent recording detected.",
            )

        raw_text = (fallback_text or "").strip()
        if not raw_text:
            return STTResponse(
                transcript="",
                raw_transcript="",
                language=language_hint if language_hint in ("en", "hi", "hinglish") else "en",  # type: ignore[arg-type]
                confidence=0.0,
                needs_confirmation=True,
                confirmation_reason=(
                    "Offline mode: server STT API key is not configured. "
                    "Use browser speech capture or type your question below."
                ),
                provider=self.provider_name,
                provider_mode="fallback_labelled",
                warning="Server STT provider is in labelled fallback mode.",
            )

        cleaned, removed = clean_speech_transcript(raw_text)
        lang_res = detect_language(cleaned)
        conf, needs_conf, reason, spans = analyze_transcript_quality(cleaned, 0.80, diag)
        return STTResponse(
            transcript=cleaned,
            raw_transcript=raw_text,
            filler_words_removed=removed,
            language=lang_res.language,  # type: ignore[arg-type]
            confidence=conf,
            needs_confirmation=needs_conf,
            confirmation_reason=reason,
            uncertain_spans=spans,
            provider=self.provider_name,
            provider_mode="fallback_labelled",
            warning="Transcript refined via labelled offline STT fallback.",
        )


def get_stt_provider(settings: Settings) -> STTProvider:
    choice = settings.stt_provider
    if choice in ("auto", "gemini") and settings.gemini_api_key:
        return GeminiSTTProvider(settings.gemini_api_key, settings.gemini_stt_model)
    if choice in ("auto", "openai") and settings.openai_api_key:
        return OpenAISTTProvider(settings.openai_api_key)
    if choice in ("auto", "deepgram") and settings.deepgram_api_key:
        return DeepgramSTTProvider(settings.deepgram_api_key)
    return LabelledFallbackSTTProvider()
