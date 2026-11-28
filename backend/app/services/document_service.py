from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import DocumentProcessingError, NotFoundError, ValidationError
from app.core.logging import get_logger
from app.core.security import (
    ALLOWED_MIME_TYPES,
    compute_sha256,
    sanitize_filename,
    validate_upload_bytes,
)
from app.models.chunk import DocumentChunk
from app.models.document import Document, DocumentCheckpoint, DocumentPage
from app.models.user import User
from app.rag.chunker import chunk_pages
from app.rag.cleaner import clean_extracted_text
from app.rag.embeddings import EmbeddingProvider, get_embedding_provider
from app.rag.extractor import extract_document
from app.services.storage import LocalDocumentStorage
from app.voice.language import detect_language

logger = get_logger(__name__)


async def ensure_user_exists(session: AsyncSession, user_id: str) -> User:
    user = await session.get(User, user_id)
    if user is None:
        user = User(id=user_id, display_name=f"User {user_id}")
        session.add(user)
        await session.flush()
    return user


class DocumentService:
    """Handles document upload, deduplication, checkpointed RAG ingestion, and reprocessing."""

    def __init__(
        self,
        settings: Settings,
        storage: LocalDocumentStorage | None = None,
        embedder: EmbeddingProvider | None = None,
    ) -> None:
        self.settings = settings
        self.storage = storage or LocalDocumentStorage(settings)
        self.embedder = embedder or get_embedding_provider(settings)

    async def ingest_bytes(
        self,
        session: AsyncSession,
        *,
        user_id: str,
        filename: str,
        data: bytes,
        declared_mime: str | None = None,
        title: str | None = None,
    ) -> tuple[Document, bool]:
        await ensure_user_exists(session, user_id)
        safe_name = sanitize_filename(filename)
        actual_mime, sha256 = validate_upload_bytes(
            data,
            safe_name,
            declared_mime,
            self.settings.awaaz_max_upload_bytes,
        )

        # Duplicate detection scoped strictly per user
        existing = (
            await session.execute(
                select(Document).where(Document.user_id == user_id, Document.sha256_hash == sha256)
            )
        ).scalar_one_or_none()
        if existing is not None:
            logger.info(
                "Duplicate document detected for user",
                extra={"extra_data": {"document_id": existing.id, "status": existing.status}},
            )
            if existing.status == "failed":
                await self.process_document(session, existing, data=data, resume_from_checkpoint=True)
                await session.commit()
                await session.refresh(existing)
            return existing, True

        stored_path = self.storage.save_bytes(user_id, safe_name, data)
        doc = Document(
            user_id=user_id,
            title=(title or safe_name)[:250],
            original_filename=safe_name,
            mime_type=actual_mime,
            source_type=ALLOWED_MIME_TYPES[actual_mime],
            file_size_bytes=len(data),
            sha256_hash=sha256,
            storage_path=stored_path,
            status="pending",
        )
        session.add(doc)
        await session.flush()

        await self._upsert_checkpoint(session, doc.id, stage="validated", last_page=0, payload={})
        await self.process_document(session, doc, data=data, resume_from_checkpoint=False)
        await session.commit()
        await session.refresh(doc)
        return doc, False

    async def ingest_pasted_text(
        self,
        session: AsyncSession,
        *,
        user_id: str,
        title: str,
        text: str,
    ) -> tuple[Document, bool]:
        cleaned = text.strip()
        if len(cleaned) < 10:
            raise ValidationError("Pasted text must contain at least 10 characters.")
        if len(cleaned) > self.settings.awaaz_max_pasted_chars:
            raise ValidationError("Pasted text exceeds maximum allowed length.")
        data = cleaned.encode("utf-8")
        safe_title = sanitize_filename(title) or "pasted_note"
        return await self.ingest_bytes(
            session,
            user_id=user_id,
            filename=f"{safe_title}.txt",
            data=data,
            declared_mime="text/plain",
            title=title.strip(),
        )

    async def _upsert_checkpoint(
        self,
        session: AsyncSession,
        document_id: str,
        *,
        stage: str,
        last_page: int,
        payload: dict,
    ) -> None:
        cp = (
            await session.execute(
                select(DocumentCheckpoint).where(DocumentCheckpoint.document_id == document_id)
            )
        ).scalar_one_or_none()
        if cp is None:
            cp = DocumentCheckpoint(
                document_id=document_id,
                stage=stage,
                last_completed_page=last_page,
                payload_json=payload,
            )
            session.add(cp)
        else:
            cp.stage = stage
            cp.last_completed_page = last_page
            cp.payload_json = payload
            cp.updated_at = datetime.now(UTC)
        await session.flush()

    async def process_document(
        self,
        session: AsyncSession,
        doc: Document,
        *,
        data: bytes | None = None,
        force_ocr: bool = False,
        resume_from_checkpoint: bool = True,
    ) -> Document:
        """Execute checkpointed extraction -> cleaning -> chunking -> embedding -> indexing."""
        doc.status = "processing"
        doc.error_message = None
        await session.flush()

        try:
            cp = (
                await session.execute(
                    select(DocumentCheckpoint).where(DocumentCheckpoint.document_id == doc.id)
                )
            ).scalar_one_or_none()

            raw_bytes = data if data is not None else self.storage.read_bytes(doc.storage_path, doc.user_id)
            if compute_sha256(raw_bytes) != doc.sha256_hash:
                raise DocumentProcessingError("Stored document integrity check failed (SHA-256 mismatch).")

            existing_pages = (
                await session.execute(
                    select(DocumentPage)
                    .where(DocumentPage.document_id == doc.id)
                    .order_by(DocumentPage.page_number)
                )
            ).scalars().all()

            can_reuse_pages = (
                resume_from_checkpoint
                and not force_ocr
                and cp is not None
                and cp.stage in ("extracted", "cleaned", "chunked", "embedded")
                and len(existing_pages) > 0
            )

            cleaned_pages: list[tuple[int, str]] = []
            warnings: list[str] = []
            languages_seen: set[str] = set()

            if can_reuse_pages:
                for p in existing_pages:
                    cleaned_pages.append((p.page_number, p.cleaned_text))
                    if p.cleaned_text.strip():
                        languages_seen.add(detect_language(p.cleaned_text).language)
            else:
                await session.execute(delete(DocumentPage).where(DocumentPage.document_id == doc.id))
                extraction = extract_document(raw_bytes, doc.mime_type, force_ocr=force_ocr)
                doc.ocr_used = extraction.ocr_used
                doc.ocr_engine = extraction.ocr_engine
                doc.source_type = extraction.source_type
                doc.page_count = len(extraction.pages)
                warnings.extend(extraction.warnings)

                for ep in extraction.pages:
                    cleaned = clean_extracted_text(ep.raw_text)
                    if cleaned.strip():
                        languages_seen.add(detect_language(cleaned).language)
                    page_row = DocumentPage(
                        document_id=doc.id,
                        user_id=doc.user_id,
                        page_number=ep.page_number,
                        raw_text=ep.raw_text,
                        cleaned_text=cleaned,
                        ocr_confidence=ep.ocr_confidence,
                        extraction_method=ep.extraction_method,
                    )
                    session.add(page_row)
                    cleaned_pages.append((ep.page_number, cleaned))

                await self._upsert_checkpoint(
                    session,
                    doc.id,
                    stage="extracted",
                    last_page=len(cleaned_pages),
                    payload={"warnings": warnings},
                )

            non_empty_pages = [(p, txt) for p, txt in cleaned_pages if txt.strip()]
            if not non_empty_pages:
                raise DocumentProcessingError(
                    "No readable text could be extracted from this document. "
                    + (" ".join(warnings) if warnings else "Please upload a clearer scan or paste the text.")
                )

            chunks = chunk_pages(non_empty_pages)
            await self._upsert_checkpoint(
                session,
                doc.id,
                stage="chunked",
                last_page=len(cleaned_pages),
                payload={"chunk_count": len(chunks)},
            )

            embeddings = await self.embedder.embed_texts([c.content for c in chunks])
            await self._upsert_checkpoint(
                session,
                doc.id,
                stage="embedded",
                last_page=len(cleaned_pages),
                payload={"embedding_provider": self.embedder.provider_name},
            )

            await session.execute(delete(DocumentChunk).where(DocumentChunk.document_id == doc.id))
            for draft, vec in zip(chunks, embeddings, strict=True):
                chunk_row = DocumentChunk(
                    document_id=doc.id,
                    user_id=doc.user_id,
                    chunk_index=draft.chunk_index,
                    page_number=draft.page_number,
                    section_title=draft.section_title,
                    content=draft.content,
                    token_estimate=draft.token_estimate,
                    char_start=draft.char_start,
                    char_end=draft.char_end,
                    embedding=vec,
                    metadata_json={
                        "document_title": doc.title,
                        "source_type": doc.source_type,
                    },
                )
                session.add(chunk_row)

            doc.chunk_count = len(chunks)
            doc.detected_languages = sorted(languages_seen) or ["en"]
            doc.processing_warnings = list(dict.fromkeys(warnings))
            doc.status = "completed"
            doc.metadata_json = {
                **doc.metadata_json,
                "embedding_provider": self.embedder.provider_name,
                "embedding_model": self.embedder.model_name,
            }
            await self._upsert_checkpoint(
                session,
                doc.id,
                stage="indexed",
                last_page=len(cleaned_pages),
                payload={"chunk_count": len(chunks)},
            )
            return doc
        except Exception as exc:
            doc.status = "failed"
            doc.error_message = str(exc)
            await session.flush()
            logger.error(
                "Document ingestion failed",
                extra={"extra_data": {"document_id": doc.id, "error": str(exc)}},
            )
            if isinstance(exc, DocumentProcessingError):
                raise
            raise DocumentProcessingError(f"Document processing failed: {exc}") from exc

    async def list_documents(self, session: AsyncSession, user_id: str) -> list[Document]:
        stmt = (
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc())
        )
        return list((await session.execute(stmt)).scalars().all())

    async def get_document(self, session: AsyncSession, user_id: str, document_id: str) -> Document:
        stmt = select(Document).where(Document.id == document_id, Document.user_id == user_id)
        doc = (await session.execute(stmt)).scalar_one_or_none()
        if doc is None:
            raise NotFoundError("Document not found.")
        return doc

    async def get_document_pages(
        self, session: AsyncSession, user_id: str, document_id: str
    ) -> list[DocumentPage]:
        await self.get_document(session, user_id, document_id)
        stmt = (
            select(DocumentPage)
            .where(DocumentPage.document_id == document_id, DocumentPage.user_id == user_id)
            .order_by(DocumentPage.page_number)
        )
        return list((await session.execute(stmt)).scalars().all())

    async def reprocess_document(
        self,
        session: AsyncSession,
        user_id: str,
        document_id: str,
        *,
        force_ocr: bool = False,
        resume_from_checkpoint: bool = True,
    ) -> Document:
        doc = await self.get_document(session, user_id, document_id)
        await self.process_document(
            session,
            doc,
            force_ocr=force_ocr,
            resume_from_checkpoint=resume_from_checkpoint,
        )
        await session.commit()
        await session.refresh(doc)
        return doc

    async def delete_document(self, session: AsyncSession, user_id: str, document_id: str) -> None:
        doc = await self.get_document(session, user_id, document_id)
        storage_path = doc.storage_path
        await session.delete(doc)
        await session.commit()
        self.storage.delete_file(storage_path, user_id)
