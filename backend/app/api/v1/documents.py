from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile, status

from app.api.deps import CurrentUserId, DBSession, DocServiceDep
from app.schemas.document import (
    DocumentPageResponse,
    DocumentResponse,
    DocumentUploadResponse,
    PasteDocumentRequest,
    ReprocessRequest,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    user_id: CurrentUserId,
    session: DBSession,
    service: DocServiceDep,
) -> list[DocumentResponse]:
    docs = await service.list_documents(session, user_id)
    return [DocumentResponse.model_validate(d, from_attributes=True) for d in docs]


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    user_id: CurrentUserId,
    session: DBSession,
    service: DocServiceDep,
    file: Annotated[UploadFile, File(...)],
    title: Annotated[str | None, Form()] = None,
) -> DocumentUploadResponse:
    data = await file.read()
    doc, duplicate = await service.ingest_bytes(
        session,
        user_id=user_id,
        filename=file.filename or "document",
        data=data,
        declared_mime=file.content_type,
        title=title,
    )
    msg = (
        "Duplicate document detected; returning existing processed document."
        if duplicate
        else "Document uploaded and indexed successfully."
    )
    return DocumentUploadResponse(
        document=DocumentResponse.model_validate(doc, from_attributes=True),
        duplicate_detected=duplicate,
        message=msg,
    )


@router.post("/paste", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def paste_document(
    payload: PasteDocumentRequest,
    user_id: CurrentUserId,
    session: DBSession,
    service: DocServiceDep,
) -> DocumentUploadResponse:
    doc, duplicate = await service.ingest_pasted_text(
        session,
        user_id=user_id,
        title=payload.title,
        text=payload.text,
    )
    return DocumentUploadResponse(
        document=DocumentResponse.model_validate(doc, from_attributes=True),
        duplicate_detected=duplicate,
        message="Duplicate text detected; returning existing document."
        if duplicate
        else "Text saved and indexed successfully.",
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    user_id: CurrentUserId,
    session: DBSession,
    service: DocServiceDep,
) -> DocumentResponse:
    doc = await service.get_document(session, user_id, document_id)
    return DocumentResponse.model_validate(doc, from_attributes=True)


@router.get("/{document_id}/pages", response_model=list[DocumentPageResponse])
async def get_document_pages(
    document_id: str,
    user_id: CurrentUserId,
    session: DBSession,
    service: DocServiceDep,
) -> list[DocumentPageResponse]:
    pages = await service.get_document_pages(session, user_id, document_id)
    return [DocumentPageResponse.model_validate(p, from_attributes=True) for p in pages]


@router.post("/{document_id}/reprocess", response_model=DocumentResponse)
async def reprocess_document(
    document_id: str,
    payload: ReprocessRequest,
    user_id: CurrentUserId,
    session: DBSession,
    service: DocServiceDep,
) -> DocumentResponse:
    doc = await service.reprocess_document(
        session,
        user_id,
        document_id,
        force_ocr=payload.force_ocr,
        resume_from_checkpoint=payload.resume_from_checkpoint,
    )
    return DocumentResponse.model_validate(doc, from_attributes=True)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    user_id: CurrentUserId,
    session: DBSession,
    service: DocServiceDep,
) -> None:
    await service.delete_document(session, user_id, document_id)
