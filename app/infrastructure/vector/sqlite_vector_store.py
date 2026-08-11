import json

import numpy as np
from sqlalchemy.orm import Session

from app.domain.retrieval import SearchHit, VectorRecord
from app.infrastructure.db.models import ChunkEmbedding


class SqliteVectorStore:
    def __init__(self, db: Session) -> None:
        self._db = db

    def upsert(
        self,
        kb_id: str,
        document_id: str,
        model: str,
        records: list[VectorRecord],
    ) -> None:
        self.delete_by_document(document_id)
        self._db.add_all(
            [
                ChunkEmbedding(
                    kb_id=kb_id,
                    document_id=document_id,
                    chunk_id=record.chunk_id,
                    model=model,
                    dim=len(record.vector),
                    vector=json.dumps(record.vector),
                )
                for record in records
            ]
        )
        self._db.flush()

    def search(
        self, kb_id: str, query_vector: list[float], top_k: int
    ) -> list[SearchHit]:
        rows = (
            self._db.query(ChunkEmbedding).filter(ChunkEmbedding.kb_id == kb_id).all()
        )
        if not rows:
            return []
        matrix = np.array([json.loads(row.vector) for row in rows], dtype=np.float32)
        query = np.array(query_vector, dtype=np.float32)

        denominator = np.linalg.norm(matrix, axis=1) * np.linalg.norm(query)
        denominator[denominator == 0] = 1e-10
        scores = matrix @ query / denominator

        top_indices = np.argsort(scores)[::-1][:top_k]

        return [
            SearchHit(chunk_id=rows[index].chunk_id, score=float(scores[index]))
            for index in top_indices
        ]

    def delete_by_document(self, document_id: str) -> None:
        self._db.query(ChunkEmbedding).filter(
            ChunkEmbedding.document_id == document_id
        ).delete(synchronize_session=False)
