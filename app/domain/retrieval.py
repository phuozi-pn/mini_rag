from dataclasses import dataclass


@dataclass(frozen=True)
class VectorRecord:
    chunk_id: str
    vector: list[float]


@dataclass(frozen=True)
class SearchHit:
    chunk_id: str
    score: float


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    document_id: str
    filename: str
    seq: int
    content: str
    score: float
