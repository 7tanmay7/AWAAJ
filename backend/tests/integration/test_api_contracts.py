from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.evaluation.runner import build_pdf_bytes


@pytest.mark.asyncio
async def test_full_understand_user_journey_and_isolation(api_client: AsyncClient) -> None:
    # 1. Health check reports honest fallback/local modes
    h = await api_client.get("/api/v1/health")
    assert h.status_code == 200
    body = h.json()
    assert body["status"] == "ok"
    assert "understand" in body["modules_enabled"]

    # 2. Upload hospital discharge PDF as user-alpha
    pdf_bytes = build_pdf_bytes(
        [
            "CITYCARE HOSPITAL DISCHARGE\nMEDICATIONS:\nTab Metformin 500 mg BD after meals.\n",
            "BILL SUMMARY:\nBalance Due: Rs. 8,500.\nFollow-up Date: 05/12/2026.\n",
        ]
    )
    up = await api_client.post(
        "/api/v1/documents/upload",
        headers={"X-User-Id": "user-alpha"},
        files={"file": ("discharge.pdf", pdf_bytes, "application/pdf")},
        data={"title": "Ramesh Discharge Summary"},
    )
    assert up.status_code == 201
    up_data = up.json()
    assert up_data["duplicate_detected"] is False
    doc_id = up_data["document"]["id"]
    assert up_data["document"]["status"] == "completed"
    assert up_data["document"]["page_count"] == 2

    # 3. Duplicate upload returns existing document cleanly
    dup = await api_client.post(
        "/api/v1/documents/upload",
        headers={"X-User-Id": "user-alpha"},
        files={"file": ("discharge.pdf", pdf_bytes, "application/pdf")},
    )
    assert dup.status_code == 201
    assert dup.json()["duplicate_detected"] is True

    # 4. Another user cannot read user-alpha's document
    forbidden = await api_client.get(
        f"/api/v1/documents/{doc_id}",
        headers={"X-User-Id": "user-beta"},
    )
    assert forbidden.status_code == 404

    # 5. Create conversation & ask Hinglish question
    conv_res = await api_client.post(
        "/api/v1/conversations",
        headers={"X-User-Id": "user-alpha"},
        json={"document_id": doc_id, "title": "Discharge Help", "preferred_language": "hinglish"},
    )
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["id"]

    turn = await api_client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        headers={"X-User-Id": "user-alpha"},
        json={
            "message": "Mujhe Metformin dawai kab leni hai aur kitna bill baki hai?",
            "preferred_language": "hinglish",
        },
    )
    assert turn.status_code == 200
    t_body = turn.json()
    structured = t_body["assistant_message"]["structured_response"]
    assert structured["response_type"] == "explanation"
    assert structured["grounding_verified"] is True
    assert len(structured["citations"]) >= 1
    assert any(c["page_number"] in (1, 2) for c in structured["citations"])

    # 6. Voice STT labelled fallback + TTS endpoint
    tts = await api_client.post(
        "/api/v1/voice/tts",
        headers={"X-User-Id": "user-alpha"},
        json={"text": "Take Metformin 500 mg after meals.", "language": "en"},
    )
    assert tts.status_code == 200
    assert tts.json()["provider_mode"] == "fallback_labelled"
