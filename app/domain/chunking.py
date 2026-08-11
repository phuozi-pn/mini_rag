from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    seq: int
    content: str


def split_text(text: str, chunk_size: int, overlap: int) -> list[TextChunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size 必须大于 0")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap 必须在 [0, chunk_size) 区间内")

    normalized = _normalize(text)
    if not normalized:
        return []

    step = chunk_size - overlap
    chunks: list[TextChunk] = []
    start = 0
    seq = 0

    while start < len(normalized):
        piece = normalized[start : start + chunk_size].strip()
        if piece:
            chunks.append(TextChunk(seq=seq, content=piece))
            seq += 1
        start += step

    return chunks


def _normalize(text: str) -> str:
    lines = (line.strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line).strip()
