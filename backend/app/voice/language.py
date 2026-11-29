from __future__ import annotations

import re
from dataclasses import dataclass

DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
LATIN_RE = re.compile(r"[A-Za-z]")
WORD_RE = re.compile(r"[A-Za-z\u0900-\u097F]+")

HINGLISH_MARKERS = {
    "kya", "hai", "hain", "ko", "ki", "ka", "ke", "mein", "me", "se", "par",
    "kab", "kaise", "kitna", "kitni", "kyu", "kyun", "kahan", "kaun", "kon",
    "mujhe", "humko", "mera", "meri", "mere", "aap", "tum", "ye", "yeh", "woh",
    "wo", "aur", "lekin", "magar", "toh", "bhi", "nahi", "nahin", "haan",
    "samjhao", "samajh", "batao", "bataiye", "bataye", "padho", "padh",
    "dawai", "dava", "dawaiya", "dawaiyan", "goli", "khana", "khane",
    "subah", "sham", "raat", "din", "daktar", "aspatal", "kharcha", "paisa",
    "paise", "rupaye", "tarikh", "dubara", "lena", "leni", "lene", "dena",
    "karna", "karni", "karo", "chahiye", "milega", "hogaya", "hoga", "tha", "thi",
    "kripya", "please", "bata", "likha", "likhi", "iska", "iski", "matlab",
}


@dataclass
class LanguageResult:
    language: str  # en | hi | hinglish
    confidence: float
    script_profile: dict[str, float]


def detect_language(text: str) -> LanguageResult:
    """Detect English, Hindi (Devanagari), or Hinglish (code-switched/Romanized Hindi)."""
    if not text or not text.strip():
        return LanguageResult(
            language="en",
            confidence=0.5,
            script_profile={"devanagari_ratio": 0.0, "latin_ratio": 0.0, "hinglish_ratio": 0.0},
        )

    dev_chars = len(DEVANAGARI_RE.findall(text))
    lat_chars = len(LATIN_RE.findall(text))
    total_alpha = max(1, dev_chars + lat_chars)
    dev_ratio = round(dev_chars / total_alpha, 3)
    lat_ratio = round(lat_chars / total_alpha, 3)

    words = [w.lower() for w in WORD_RE.findall(text)]
    hinglish_hits = sum(1 for w in words if w in HINGLISH_MARKERS)
    hinglish_ratio = round(hinglish_hits / max(1, len(words)), 3)

    profile = {
        "devanagari_ratio": dev_ratio,
        "latin_ratio": lat_ratio,
        "hinglish_ratio": hinglish_ratio,
    }

    # Mixed Devanagari + meaningful Latin -> Hinglish
    if dev_ratio >= 0.15 and lat_ratio >= 0.25:
        conf = min(0.95, 0.7 + min(dev_ratio, lat_ratio))
        return LanguageResult(language="hinglish", confidence=round(conf, 3), script_profile=profile)

    # Predominantly Devanagari -> Hindi
    if dev_ratio >= 0.5:
        return LanguageResult(
            language="hi",
            confidence=round(min(0.99, 0.65 + dev_ratio * 0.34), 3),
            script_profile=profile,
        )

    # Romanized Hindi / code-switched English-Hindi
    if hinglish_hits >= 2 or (len(words) <= 4 and hinglish_hits >= 1) or hinglish_ratio >= 0.18:
        conf = min(0.94, 0.65 + hinglish_ratio * 0.8)
        return LanguageResult(language="hinglish", confidence=round(conf, 3), script_profile=profile)

    return LanguageResult(
        language="en",
        confidence=round(min(0.97, 0.72 + lat_ratio * 0.25 - hinglish_ratio * 0.4), 3),
        script_profile=profile,
    )
