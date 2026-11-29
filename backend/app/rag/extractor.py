from __future__ import annotations

import base64
import contextlib
import io
import shutil
from dataclasses import dataclass, field
from typing import Any

import fitz  # PyMuPDF
import httpx
from PIL import Image

from app.core.config import get_settings
from app.core.exceptions import DocumentProcessingError
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ExtractedPage:
    page_number: int
    raw_text: str
    extraction_method: str  # pymupdf | rapidocr | pytesseract | plain_text | unavailable
    ocr_confidence: float | None = None
    warnings: list[str] = field(default_factory=list)


@dataclass
class ExtractionResult:
    pages: list[ExtractedPage]
    ocr_used: bool
    ocr_engine: str | None
    source_type: str  # pdf | scanned_pdf | image | text
    warnings: list[str] = field(default_factory=list)


class OCREngine:
    """OCR adapter supporting Tesseract (if binary exists) and RapidOCR ONNX."""

    def __init__(self) -> None:
        self._rapidocr: Any | None = None
        self._rapidocr_checked = False

    def _get_rapidocr(self) -> Any | None:
        if not self._rapidocr_checked:
            self._rapidocr_checked = True
            try:
                from rapidocr_onnxruntime import RapidOCR  # type: ignore[import-untyped]

                self._rapidocr = RapidOCR()
            except Exception as exc:
                logger.warning("RapidOCR unavailable", extra={"extra_data": {"error": str(exc)}})
                self._rapidocr = None
        return self._rapidocr

    def has_tesseract(self) -> bool:
        return shutil.which("tesseract") is not None

    def extract_from_image_bytes(self, image_bytes: bytes) -> tuple[str, float | None, str, list[str]]:
        """Run OCR on PNG/JPG bytes. Returns (text, confidence, engine_name, warnings)."""
        warnings: list[str] = []
        # 1. Prefer Tesseract if installed with multilingual support
        if self.has_tesseract():
            try:
                import pytesseract  # type: ignore[import-untyped]

                img = Image.open(io.BytesIO(image_bytes))
                try:
                    text = pytesseract.image_to_string(img, lang="eng+hin")
                except Exception:
                    text = pytesseract.image_to_string(img, lang="eng")
                    warnings.append("Tesseract Hindi pack unavailable; used English OCR.")
                return text.strip(), 0.85 if text.strip() else 0.0, "pytesseract", warnings
            except Exception as exc:
                warnings.append(f"Tesseract OCR failed ({exc}); trying RapidOCR.")

        # 2. Pure-Python ONNX RapidOCR
        rapid = self._get_rapidocr()
        if rapid is not None:
            try:
                import numpy as np

                rgb_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
                arr = np.array(rgb_img)
                result, _ = rapid(arr)
                if not result:
                    return "", 0.0, "rapidocr", ["No text detected in scanned image."]
                lines: list[str] = []
                scores: list[float] = []
                for item in result:
                    # RapidOCR item: [box, text, score]
                    if len(item) >= 3:
                        lines.append(str(item[1]))
                        with contextlib.suppress(TypeError, ValueError):
                            scores.append(float(item[2]))
                avg_conf = sum(scores) / len(scores) if scores else 0.75
                if avg_conf < 0.72:
                    warnings.append(
                        f"Low OCR confidence ({avg_conf:.2f}); please verify dates, numbers, and names."
                    )
                return "\n".join(lines).strip(), round(avg_conf, 3), "rapidocr", warnings
            except Exception as exc:
                warnings.append(f"RapidOCR execution failed: {exc}")

        # 3. Gemini Vision OCR fallback (useful in slim serverless environments without local OCR binaries)
        settings = get_settings()
        if settings.gemini_api_key:
            try:
                b64 = base64.b64encode(image_bytes).decode("ascii")
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
                )
                with httpx.Client(timeout=20.0) as client:
                    resp = client.post(
                        url,
                        json={
                            "contents": [
                                {
                                    "parts": [
                                        {
                                            "text": (
                                                "Extract all visible text from this document image verbatim. "
                                                "Preserve dates, numbers, dosages, and amounts accurately."
                                            )
                                        },
                                        {"inline_data": {"mime_type": "image/png", "data": b64}},
                                    ]
                                }
                            ]
                        },
                    )
                    resp.raise_for_status()
                    payload = resp.json()
                text = (
                    payload.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                    .strip()
                )
                if text:
                    return text, 0.85, "gemini_vision_ocr", warnings
            except Exception as exc:
                warnings.append(f"Gemini Vision OCR fallback failed: {exc}")

        warnings.append("Labelled OCR fallback: no OCR engine available in this environment.")
        return "", None, "unavailable", warnings


_ocr_engine = OCREngine()


def extract_document(
    data: bytes,
    mime_type: str,
    *,
    force_ocr: bool = False,
    ocr_engine: OCREngine | None = None,
) -> ExtractionResult:
    """Extract per-page text from PDF, scanned PDF, JPG, PNG, or plain text."""
    engine = ocr_engine or _ocr_engine
    all_warnings: list[str] = []

    if mime_type == "text/plain":
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("latin-1", errors="replace")
        pages = [
            ExtractedPage(
                page_number=1,
                raw_text=text,
                extraction_method="plain_text",
                ocr_confidence=1.0,
            )
        ]
        return ExtractionResult(
            pages=pages,
            ocr_used=False,
            ocr_engine=None,
            source_type="text",
        )

    if mime_type in ("image/jpeg", "image/jpg", "image/png"):
        try:
            Image.open(io.BytesIO(data)).verify()
        except Exception as exc:
            raise DocumentProcessingError("Corrupted or unreadable image file.") from exc

        text, conf, used_engine, warnings = engine.extract_from_image_bytes(data)
        all_warnings.extend(warnings)
        page = ExtractedPage(
            page_number=1,
            raw_text=text,
            extraction_method=used_engine,
            ocr_confidence=conf,
            warnings=warnings,
        )
        return ExtractionResult(
            pages=[page],
            ocr_used=True,
            ocr_engine=used_engine,
            source_type="image",
            warnings=all_warnings,
        )

    if mime_type == "application/pdf":
        try:
            pdf = fitz.open(stream=data, filetype="pdf")
        except Exception as exc:
            raise DocumentProcessingError("Corrupted or unreadable PDF file.") from exc

        if pdf.page_count == 0:
            raise DocumentProcessingError("PDF contains zero pages.")

        pdf_pages: list[ExtractedPage] = []
        ocr_used = False
        used_ocr_engine: str | None = None
        text_pages = 0

        try:
            for idx in range(pdf.page_count):
                page = pdf.load_page(idx)
                extracted = "" if force_ocr else page.get_text("text").strip()
                if len(extracted) >= 40 and not force_ocr:
                    text_pages += 1
                    pdf_pages.append(
                        ExtractedPage(
                            page_number=idx + 1,
                            raw_text=extracted,
                            extraction_method="pymupdf",
                            ocr_confidence=1.0,
                        )
                    )
                else:
                    # Scanned page or image-only page: render and run OCR
                    pix = page.get_pixmap(dpi=200)
                    img_bytes = pix.tobytes("png")
                    ocr_text, conf, eng_name, warnings = engine.extract_from_image_bytes(img_bytes)
                    ocr_used = True
                    used_ocr_engine = eng_name
                    all_warnings.extend(warnings)
                    # Keep whatever small embedded text existed if OCR returned empty
                    final_text = ocr_text or extracted
                    pdf_pages.append(
                        ExtractedPage(
                            page_number=idx + 1,
                            raw_text=final_text,
                            extraction_method=eng_name if ocr_text else "pymupdf",
                            ocr_confidence=conf,
                            warnings=warnings,
                        )
                    )
        finally:
            pdf.close()

        source_type = "scanned_pdf" if ocr_used and text_pages == 0 else "pdf"
        return ExtractionResult(
            pages=pdf_pages,
            ocr_used=ocr_used,
            ocr_engine=used_ocr_engine,
            source_type=source_type,
            warnings=list(dict.fromkeys(all_warnings)),
        )

    raise DocumentProcessingError(f"Unsupported MIME type for extraction: {mime_type}")
