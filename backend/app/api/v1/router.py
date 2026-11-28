from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import conversations, documents, evaluation, health, voice

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(documents.router)
api_router.include_router(conversations.router)
api_router.include_router(voice.router)
api_router.include_router(evaluation.router)
# Modular extension slot:
# Future EXPRESS and NAVIGATE routers mount cleanly here under /api/v1/express and /api/v1/navigate
