from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.domain.enums import DocumentStatus


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    kb_id: str
    filename: str
    size_bytes: int
    status: DocumentStatus
    error_message: str | None
    chunk_count: int
    created_at: datetime


class ChunkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    seq: int
    content: str
    char_count: int
