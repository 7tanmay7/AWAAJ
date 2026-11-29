from __future__ import annotations

import re
import unicodedata

CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
DEHYPHENATE_RE = re.compile(r"([A-Za-z]{2,})-\n([a-z]{2,})")
MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
PAGE_ARTIFACT_RE = re.compile(r"^\s*page\s+\d+\s*(of\s+\d+)?\s*$", re.IGNORECASE)


def clean_extracted_text(text: str) -> str:
    """Clean PDF/OCR artifacts while preserving dates, dosages, amounts, and layout structure."""
    if not text:
        return ""

    # Normalize Unicode safely (keeps Devanagari combining marks intact)
    normalized = unicodedata.normalize("NFC", text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = CONTROL_CHARS_RE.sub("", normalized)

    # Rejoin words split across lines with a soft hyphen, without touching numeric ranges like 1-0-1
    normalized = DEHYPHENATE_RE.sub(r"\1\2", normalized)

    cleaned_lines: list[str] = []
    for raw_line in normalized.split("\n"):
        line = MULTI_SPACE_RE.sub(" ", raw_line).strip()
        if PAGE_ARTIFACT_RE.match(line):
            continue
        cleaned_lines.append(line)

    joined = "\n".join(cleaned_lines)
    joined = MULTI_NEWLINE_RE.sub("\n\n", joined)
    return joined.strip()
