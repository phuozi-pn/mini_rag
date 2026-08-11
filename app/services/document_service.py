from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.domain.enums import DocumentStatus
from app.domain.exceptions import NotFoundError, ValidationError
from app.domain.ports import FileStorage
from app.infrastructure.db.models import Chunk, Document
from app.services.knowledge_base_service import KnowledgeBaseService

_MIME_BY_SUFFIX = {
    ".pdf": "application/pdf",
    ".md": "text/markdown",
    ".txt": "text/plain",
}


class DocumentService:
    def __init__(self, db: Session, storage: FileStorage) -> None:
        self._db = db
        self._storage = storage
        self._kb_service = KnowledgeBaseService(db)

    def upload(
        self, kb_id: str, owner_id: str, filename: str, content: bytes
    ) -> Document:
        self._kb_service.get_owned(kb_id, owner_id)

        suffix = Path(filename).suffix.lower()
        if suffix not in settings.allowed_extension_set:
            raise ValidationError(f"文件类型不允许: {suffix}")
        if not content:
            raise ValidationError("文件内容不能为空")

        max_bytes = settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise ValidationError(f"文件大小超过限制: {settings.max_upload_size_mb} MB")

        storage_uri = self._storage.save(content, filename)

        document = Document(
            kb_id=kb_id,
            filename=filename,
            mime_type=_MIME_BY_SUFFIX.get(suffix, "application/octet-stream"),
            size_bytes=len(content),
            storage_uri=storage_uri,
            status=DocumentStatus.UPLOADED,
        )
        self._db.add(document)
        self._db.commit()
        self._db.refresh(document)
        return document

    def list_in_kb(self, kb_id: str, owner_id: str) -> list[Document]:
        self._kb_service.get_owned(kb_id, owner_id)
        return (
            self._db.query(Document)
            .filter(Document.kb_id == kb_id)
            .order_by(Document.created_at.desc())
            .all()
        )

    def get_owned(self, document_id: str, owner_id: str) -> Document:
        document = self._db.get(Document, document_id)
        if document is None:
            raise NotFoundError("文档不存在")
        self._kb_service.get_owned(document.kb_id, owner_id)
        return document

    def delete(self, document_id: str, owner_id: str) -> None:
        document = self.get_owned(document_id, owner_id)
        storage_uri = document.storage_uri

        self._db.delete(document)
        self._db.commit()
        self._storage.delete(storage_uri)

    def reset_for_retry(self, document_id: str, owner_id: str) -> Document:
        document = self.get_owned(document_id, owner_id)

        in_progress = {
            DocumentStatus.PARSING,
            DocumentStatus.CHUNKING,
            DocumentStatus.EMBEDDING,
        }
        if document.status in in_progress:
            raise ValidationError("文档正在处理中，无法重试")

        document.status = DocumentStatus.UPLOADED
        document.error_message = None
        document.chunk_count = 0
        self._db.commit()
        self._db.refresh(document)
        return document

    def list_chunks(self, document_id: str, owner_id: str) -> list[Chunk]:
        self.get_owned(document_id, owner_id)
        return (
            self._db.query(Chunk)
            .filter(Chunk.document_id == document_id)
            .order_by(Chunk.seq)
            .all()
        )
