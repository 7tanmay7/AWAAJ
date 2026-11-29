from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import user_id_var
from app.core.security import extract_user_id
from app.db.session import get_db_session
from app.services.conversation_service import ConversationService
from app.services.document_service import DocumentService

AppSettings = Annotated[Settings, Depends(get_settings)]


def get_current_user_id(
    settings: AppSettings,
    authorization: Annotated[str | None, Header()] = None,
    x_user_id: Annotated[str | None, Header()] = None,
) -> str:
    uid = extract_user_id(authorization, x_user_id, settings)
    user_id_var.set(uid)
    return uid


def get_document_service(settings: AppSettings) -> DocumentService:
    return DocumentService(settings)


def get_conversation_service(settings: AppSettings) -> ConversationService:
    return ConversationService(settings)


DBSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUserId = Annotated[str, Depends(get_current_user_id)]
DocServiceDep = Annotated[DocumentService, Depends(get_document_service)]
ConvServiceDep = Annotated[ConversationService, Depends(get_conversation_service)]
