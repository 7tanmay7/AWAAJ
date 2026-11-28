from __future__ import annotations

import re
from dataclasses import dataclass

HEADING_RE = re.compile(
    r"^(?:"
    r"#{1,4}\s+.+|"
    r"[A-Z][A-Z0-9\s/&,-]{3,60}:?|"
    r"(?:\d+\.|[A-Z]\.)\s+[A-Za-z\u0900-\u097F].{2,65}|"
    r"[A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s/()-]{2,45}:"
    r")$"
)

LIST_ITEM_RE = re.compile(r"^(?:[-*•]|\d+[.)]|[a-zA-Z][.)])\s+")


@dataclass
class ChunkDraft:
    chunk_index: int
    page_number: int
    section_title: str
    content: str
    char_start: int
    char_end: int
    token_estimate: int


def _is_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 75:
        return False
    if LIST_ITEM_RE.match(stripped) and len(stripped) > 45:
        return False
    if stripped.endswith(":") and not re.search(r"\d{1,2}:\d{2}", stripped):
        return True
    if stripped.startswith("#"):
        return True
    # All-caps short lines like "MEDICATIONS" or "DISCHARGE SUMMARY"
    alpha = [c for c in stripped if c.isalpha()]
    if len(alpha) >= 4 and all(c.isupper() for c in alpha):
        return True
    return bool(HEADING_RE.match(stripped) and len(stripped.split()) <= 8 and not stripped.endswith("."))


def _split_blocks(page_text: str) -> list[tuple[str, str, int, int]]:
    """Split a page into logical (section_title, block_text, char_start, char_end) units."""
    lines = page_text.split("\n")
    blocks: list[tuple[str, str, int, int]] = []
    current_section = "General"
    buffer: list[str] = []
    buffer_start = 0
    cursor = 0

    def flush(end_pos: int) -> None:
        nonlocal buffer, buffer_start
        text = "\n".join(buffer).strip()
        if text:
            blocks.append((current_section, text, buffer_start, max(buffer_start, end_pos)))
        buffer = []

    for line in lines:
        line_len = len(line) + 1
        stripped = line.strip()
        if not stripped:
            if buffer:
                flush(cursor)
            buffer_start = cursor + line_len
            cursor += line_len
            continue

        if _is_heading(stripped):
            if buffer:
                flush(cursor)
            current_section = stripped.lstrip("#").rstrip(":").strip()[:120] or "General"
            buffer = [stripped]
            buffer_start = cursor
        else:
            if not buffer:
                buffer_start = cursor
            buffer.append(stripped)
        cursor += line_len

    if buffer:
        flush(cursor)
    return blocks


def chunk_pages(
    pages: list[tuple[int, str]],
    *,
    max_chars: int = 700,
    min_chars: int = 120,
) -> list[ChunkDraft]:
    """Structure-aware chunking that keeps sections, lists, and page boundaries intact."""
    chunks: list[ChunkDraft] = []
    chunk_idx = 0

    for page_number, text in pages:
        if not text.strip():
            continue
        blocks = _split_blocks(text)
        current_section = "General"
        acc_parts: list[str] = []
        acc_start = 0
        acc_end = 0

        def emit(p_num: int, sec_title: str, start_idx: int, end_idx: int) -> None:
            nonlocal chunk_idx, acc_parts
            joined = "\n\n".join(acc_parts).strip()
            if not joined:
                return
            chunks.append(
                ChunkDraft(
                    chunk_index=chunk_idx,
                    page_number=p_num,
                    section_title=sec_title,
                    content=joined,
                    char_start=start_idx,
                    char_end=end_idx,
                    token_estimate=max(1, len(joined.split())),
                )
            )
            chunk_idx += 1
            acc_parts = []

        for section, block_text, start, end in blocks:
            # Flush if section changes and we already accumulated meaningful text
            if acc_parts and section != current_section and sum(len(p) for p in acc_parts) >= min_chars:
                emit(page_number, current_section, acc_start, acc_end)
                current_section = section
                acc_start = start

            if not acc_parts:
                current_section = section
                acc_start = start

            # If a single block exceeds max_chars, split on sentence/line boundaries
            if len(block_text) > max_chars:
                if acc_parts:
                    emit(page_number, current_section, acc_start, acc_end)
                    current_section = section
                sub_lines = block_text.split("\n")
                sub_buf: list[str] = []
                sub_start = start
                for sline in sub_lines:
                    candidate = "\n".join(sub_buf + [sline])
                    if sub_buf and len(candidate) > max_chars:
                        sub_text = "\n".join(sub_buf).strip()
                        chunks.append(
                            ChunkDraft(
                                chunk_index=chunk_idx,
                                page_number=page_number,
                                section_title=section,
                                content=sub_text,
                                char_start=sub_start,
                                char_end=sub_start + len(sub_text),
                                token_estimate=max(1, len(sub_text.split())),
                            )
                        )
                        chunk_idx += 1
                        sub_start += len(sub_text) + 1
                        sub_buf = [sline]
                    else:
                        sub_buf.append(sline)
                if sub_buf:
                    sub_text = "\n".join(sub_buf).strip()
                    chunks.append(
                        ChunkDraft(
                            chunk_index=chunk_idx,
                            page_number=page_number,
                            section_title=section,
                            content=sub_text,
                            char_start=sub_start,
                            char_end=end,
                            token_estimate=max(1, len(sub_text.split())),
                        )
                    )
                    chunk_idx += 1
                continue

            projected = sum(len(p) for p in acc_parts) + len(block_text) + 2
            if acc_parts and projected > max_chars:
                emit(page_number, current_section, acc_start, acc_end)
                current_section = section
                acc_start = start

            acc_parts.append(block_text)
            acc_end = end

        if acc_parts:
            emit(page_number, current_section, acc_start, acc_end)

    return chunks
