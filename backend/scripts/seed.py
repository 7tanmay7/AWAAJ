from __future__ import annotations

import asyncio
from pathlib import Path

from app.core.config import get_settings
from app.core.security import DEMO_USER_ID
from app.db.session import AsyncSessionLocal
from app.evaluation.dataset import SYNTHETIC_SAMPLE_TEXTS
from app.evaluation.runner import build_pdf_bytes, build_scanned_image_bytes
from app.services.document_service import DocumentService


async def seed_demo_data() -> None:
    settings = get_settings()
    samples_dir = Path(__file__).resolve().parents[2] / "docs" / "synthetic_samples"
    samples_dir.mkdir(parents=True, exist_ok=True)

    pdf_bytes = build_pdf_bytes(SYNTHETIC_SAMPLE_TEXTS["discharge_pdf"]["pages"])
    (samples_dir / "citycare_discharge_summary.pdf").write_bytes(pdf_bytes)

    bill_png = build_scanned_image_bytes(SYNTHETIC_SAMPLE_TEXTS["hospital_bill_scan"]["text"])
    (samples_dir / "citycare_hospital_bill_scan.png").write_bytes(bill_png)

    hindi_txt = SYNTHETIC_SAMPLE_TEXTS["hindi_notice"]["text"]
    (samples_dir / "senior_health_camp_hindi.txt").write_text(hindi_txt, encoding="utf-8")

    service = DocumentService(settings)
    async with AsyncSessionLocal() as session:
        d1, dup1 = await service.ingest_bytes(
            session,
            user_id=DEMO_USER_ID,
            filename="citycare_discharge_summary.pdf",
            data=pdf_bytes,
            declared_mime="application/pdf",
            title=SYNTHETIC_SAMPLE_TEXTS["discharge_pdf"]["title"],
        )
        print(f"Seeded discharge PDF: {d1.id} (duplicate={dup1}, chunks={d1.chunk_count})")

        d2, dup2 = await service.ingest_pasted_text(
            session,
            user_id=DEMO_USER_ID,
            title=SYNTHETIC_SAMPLE_TEXTS["hindi_notice"]["title"],
            text=hindi_txt,
        )
        print(f"Seeded Hindi camp notice: {d2.id} (duplicate={dup2}, chunks={d2.chunk_count})")

        try:
            d3, dup3 = await service.ingest_bytes(
                session,
                user_id=DEMO_USER_ID,
                filename="citycare_hospital_bill_scan.png",
                data=bill_png,
                declared_mime="image/png",
                title=SYNTHETIC_SAMPLE_TEXTS["hospital_bill_scan"]["title"],
            )
            print(f"Seeded scanned hospital bill PNG: {d3.id} (duplicate={dup3}, ocr={d3.ocr_engine}, chunks={d3.chunk_count})")
        except Exception as exc:
            print(f"Scanned PNG OCR fallback notice ({exc}); seeding text version instead.")
            d3, dup3 = await service.ingest_pasted_text(
                session,
                user_id=DEMO_USER_ID,
                title=SYNTHETIC_SAMPLE_TEXTS["hospital_bill_scan"]["title"],
                text=SYNTHETIC_SAMPLE_TEXTS["hospital_bill_scan"]["text"],
            )
            print(f"Seeded hospital bill text: {d3.id} (duplicate={dup3})")


if __name__ == "__main__":
    asyncio.run(seed_demo_data())
