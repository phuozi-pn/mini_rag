from typing import Protocol

from app.domain.retrieval import SearchHit, VectorRecord


class FileStorage(Protocol):
    def save(self, content: bytes, original_filename: str) -> str: ...

    def read(self, uri: str) -> bytes: ...

    def delete(self, uri: str) -> None: ...


class TextExtractor(Protocol):
    def extract(self, content: bytes, suffix: str) -> str: ...


class EmbeddingClient(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class VectorStore(Protocol):
    def upsert(
        self,
        kb_id: str,
        document_id: str,
        model: str,
        records: list[VectorRecord],
    ) -> None: ...

    def search(
        self, kb_id: str, query_vector: list[float], top_k: int
    ) -> list[SearchHit]: ...

    def delete_by_document(self, document_id: str) -> None: ...


class ChatClient(Protocol):
    def complete(self, system_prompt: str, user_prompt: str) -> str: ...
