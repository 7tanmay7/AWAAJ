from __future__ import annotations

import io
import struct
import wave

import pytest

from app.core.exceptions import ValidationError
from app.core.security import sign_user_token, validate_upload_bytes, verify_user_token
from app.rag.chunker import chunk_pages
from app.rag.cleaner import clean_extracted_text
from app.voice.language import detect_language
from app.voice.stt import analyze_transcript_quality, clean_speech_transcript, inspect_wav_audio


def _make_wav(amplitude: int = 0, duration_s: float = 0.5, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    n_frames = int(duration_s * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = struct.pack(f"<{n_frames}h", *([amplitude] * n_frames))
        wf.writeframes(frames)
    return buf.getvalue()


def test_cleaner_preserves_dates_amounts_and_dosages() -> None:
    raw = "Page 1 of 2\nPatient due Rs. 8,500.00 on 05/12/2026.\nTake Metfor-\nmin 500 mg 1-0-1.\n"
    cleaned = clean_extracted_text(raw)
    assert "Rs. 8,500.00" in cleaned
    assert "05/12/2026" in cleaned
    assert "Metformin 500 mg 1-0-1" in cleaned
    assert "Page 1 of 2" not in cleaned


def test_structure_aware_chunker_keeps_page_and_section() -> None:
    page1 = (
        "MEDICATIONS:\n"
        "- Tab Metformin 500 mg BD\n"
        "- Tab Amlodipine 5 mg OD\n\n"
        "FOLLOW-UP:\n"
        "Visit Dr. Kulkarni on 05/12/2026."
    )
    chunks = chunk_pages([(1, page1)], max_chars=90, min_chars=20)
    assert len(chunks) >= 2
    assert all(c.page_number == 1 for c in chunks)
    sections = {c.section_title for c in chunks}
    assert "MEDICATIONS" in sections
    assert "FOLLOW-UP" in sections


def test_multilingual_language_detection() -> None:
    assert detect_language("What medicines do I take in the morning?").language == "en"
    assert detect_language("मेरी दवाइयाँ सुबह और रात को कब लेनी हैं?").language == "hi"
    assert detect_language("Mujhe dawai subah aur raat ko kab leni hai?").language == "hinglish"


def test_stt_quality_flags_silence_and_critical_numbers() -> None:
    silent_wav = _make_wav(amplitude=0, duration_s=0.6)
    diag = inspect_wav_audio(silent_wav)
    assert diag is not None
    assert diag.is_silent is True

    conf, needs_conf, reason, spans = analyze_transcript_quality("Take 500 mg on 05/12/2026", 0.72, None)
    assert needs_conf is True
    assert reason is not None
    assert len(spans) >= 2


def test_upload_magic_byte_validation_rejects_spoofed_pdf() -> None:
    with pytest.raises(ValidationError):
        validate_upload_bytes(b"NOT_A_REAL_PDF", "fake.pdf", "application/pdf", 1024 * 1024)


def test_token_signing_and_verification() -> None:
    tok = sign_user_token("elder-user-42", "secret-key")
    assert verify_user_token(tok, "secret-key") == "elder-user-42"


def test_wispr_style_speech_cleanup_preserves_numbers() -> None:
    raw = "umm take Metformin 500 mg uhh twice daily on 05/12/2026 you know"
    cleaned, removed = clean_speech_transcript(raw)
    assert "500 mg" in cleaned
    assert "05/12/2026" in cleaned
    assert "umm" not in cleaned.lower()
    assert "uhh" not in cleaned.lower()
    assert len(removed) >= 2
