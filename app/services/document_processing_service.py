import logging
from collections.abc import Callable
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.domain.chunking import split_text
from app.domain.enums import DocumentStatus
from app.domain.ports import EmbeddingClient, FileStorage, TextExtractor, VectorStore
from app.domain.retrieval import VectorRecord
from app.infrastructure.db.models import Chunk, Document
from app.infrastructure.db.repositories import SessionLocal

logger = logging.getLogger(__name__)


class DocumentProcessingService:
    def __init__(
        self,
        storage: FileStorage,
        extractor: TextExtractor,
        embeddings: EmbeddingClient,
        vector_store_factory: Callable[[Session], VectorStore],
    ) -> None:
        self._storage = storage
        self._extractor = extractor
        self._embeddings = embeddings
        self._vector_store_factory = vector_store_factory

    def process(self, document_id: str) -> None:
        with SessionLocal() as db:
            document = db.get(Document, document_id)
            if document is None:
                logger.warning("文档不存在，跳过处理 document_id=%s", document_id)
                return

            try:
                self._run_pipeline(db, document)
            except Exception as exc:  # noqa: BLE001 后台任务必须兜住任何异常并落库
                db.rollback()
                self._mark_failed(db, document_id, exc)

    def _run_pipeline(self, db: Session, document: Document) -> None:
        self._set_status(db, document, DocumentStatus.PARSING)
        raw = self._storage.read(document.storage_uri)
        suffix = Path(document.filename).suffix.lower()
        text = self._extractor.extract(raw, suffix)

        self._set_status(db, document, DocumentStatus.CHUNKING)
        pieces = split_text(text, settings.chunk_size, settings.chunk_overlap)
        if not pieces:
            raise ValueError("解析后没有可用文本，可能是扫描件或空文件")

        vector_store = self._vector_store_factory(db)
        vector_store.delete_by_document(document.id)
        db.query(Chunk).filter(Chunk.document_id == document.id).delete()

        chunks = [
            Chunk(
                document_id=document.id,
                kb_id=document.kb_id,
                seq=piece.seq,
                content=piece.content,
                char_count=len(piece.content),
            )
            for piece in pieces
        ]
        db.add_all(chunks)
        db.flush()

        self._set_status(db, document, DocumentStatus.EMBEDDING)
        vectors = self._embeddings.embed([chunk.content for chunk in chunks])
        if len(vectors) != len(chunks):
            raise ValueError(
                f"Embedding 数量不匹配: 期望 {len(chunks)}，实际 {len(vectors)}"
            )

        vector_store.upsert(
            kb_id=document.kb_id,
            document_id=document.id,
            model=settings.embedding_model,
            records=[
                VectorRecord(chunk_id=chunk.id, vector=vector)
                for chunk, vector in zip(chunks, vectors, strict=True)
            ],
        )

        document.status = DocumentStatus.READY
        document.chunk_count = len(chunks)
        document.error_message = None
        db.commit()

        logger.info("文档处理完成 document_id=%s chunks=%d", document.id, len(chunks))

    @staticmethod
    def _set_status(db: Session, document: Document, status: DocumentStatus) -> None:
        document.status = status
        db.commit()

    @staticmethod
    def _mark_failed(db: Session, document_id: str, exc: Exception) -> None:
        logger.exception("文档处理失败 document_id=%s", document_id)
        document = db.get(Document, document_id)
        if document is None:
            return
        document.status = DocumentStatus.FAILED
        document.error_message = f"{type(exc).__name__}: {exc}"[:1000]
        db.commit()
