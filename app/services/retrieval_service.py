from sqlalchemy.orm import Session

from app.core.config import settings
from app.domain.exceptions import ValidationError
from app.domain.ports import EmbeddingClient, VectorStore
from app.domain.retrieval import RetrievedChunk
from app.infrastructure.db.models import Chunk, Document
from app.services.knowledge_base_service import KnowledgeBaseService


class RetrievalService:
    def __init__(
        self,
        db: Session,
        embeddings: EmbeddingClient,
        vector_store: VectorStore,
    ) -> None:
        self._db = db
        self._embeddings = embeddings
        self._vector_store = vector_store
        self._kb_service = KnowledgeBaseService(db)

    def search(
        self,
        kb_id: str,
        owner_id: str,
        query: str,
        top_k: int | None = None,
        min_score: float | None = None,
    ) -> list[RetrievedChunk]:
        self._kb_service.get_owned(kb_id, owner_id)
        cleaned = query.strip()
        if not cleaned:
            raise ValidationError("查询内容不能为空")
        limit = top_k or settings.search_top_k
        threshold = settings.search_min_score if min_score is None else min_score
        query_vector = self._embeddings.embed([cleaned])[0]
        hits = [
            hit
            for hit in self._vector_store.search(kb_id, query_vector, limit)
            if hit.score >= threshold
        ]
        if not hits:
            return []
        rows = (
            self._db.query(Chunk, Document.filename)
            .join(Document, Document.id == Chunk.document_id)
            .filter(Chunk.id.in_([hit.chunk_id for hit in hits]))
            .all()
        )
        detail_by_id = {chunk.id: (chunk, filename) for chunk, filename in rows}
        results: list[RetrievedChunk] = []
        for hit in hits:
            detail = detail_by_id.get(hit.chunk_id)
            if detail is None:
                continue
            chunk, filename = detail
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    filename=filename,
                    seq=chunk.seq,
                    content=chunk.content,
                    score=hit.score,
                )
            )
        return results
