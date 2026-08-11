from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_access_token
from app.domain.ports import (
    ChatClient,
    EmbeddingClient,
    FileStorage,
    TextExtractor,
    VectorStore,
)
from app.infrastructure.db.models import User
from app.infrastructure.db.repositories import get_db
from app.infrastructure.embedding.openai_embedding import (
    OpenAICompatibleEmbeddingClient,
)
from app.infrastructure.llm.openai_chat import OpenAICompatibleChatClient
from app.infrastructure.parsing.text_extractor import DefaultTextExtractor
from app.infrastructure.storage.local_storage import LocalFileStorage
from app.infrastructure.vector.sqlite_vector_store import SqliteVectorStore
from app.services.chat_service import ChatService
from app.services.document_processing_service import DocumentProcessingService
from app.services.document_service import DocumentService
from app.services.knowledge_base_service import KnowledgeBaseService
from app.services.retrieval_service import RetrievalService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

DbSession = Annotated[Session, Depends(get_db)]


@lru_cache
def _build_storage() -> FileStorage:
    return LocalFileStorage(settings.upload_dir)


@lru_cache
def _build_extractor() -> TextExtractor:
    return DefaultTextExtractor()


@lru_cache
def _build_embedding_client() -> EmbeddingClient:
    return OpenAICompatibleEmbeddingClient(
        base_url=settings.embedding_base_url,
        api_key=settings.embedding_api_key,
        model=settings.embedding_model,
        batch_size=settings.embedding_batch_size,
        timeout=settings.embedding_timeout_seconds,
    )


@lru_cache
def _build_chat_client() -> ChatClient:
    return OpenAICompatibleChatClient(
        base_url=settings.chat_base_url,
        api_key=settings.chat_api_key,
        model=settings.chat_model,
        timeout=settings.chat_timeout_seconds,
        temperature=settings.chat_temperature,
    )


def get_chat_client() -> ChatClient:
    return _build_chat_client()


def get_storage() -> FileStorage:
    return _build_storage()


def get_extractor() -> TextExtractor:
    return _build_extractor()


def get_embedding_client() -> EmbeddingClient:
    return _build_embedding_client()


def get_vector_store(db: DbSession) -> VectorStore:
    return SqliteVectorStore(db)


def get_kb_service(db: DbSession) -> KnowledgeBaseService:
    return KnowledgeBaseService(db)


def get_document_service(
    db: DbSession,
    storage: Annotated[FileStorage, Depends(get_storage)],
) -> DocumentService:
    return DocumentService(db, storage)


def get_processing_service(
    storage: Annotated[FileStorage, Depends(get_storage)],
    extractor: Annotated[TextExtractor, Depends(get_extractor)],
    embeddings: Annotated[EmbeddingClient, Depends(get_embedding_client)],
) -> DocumentProcessingService:
    return DocumentProcessingService(storage, extractor, embeddings, SqliteVectorStore)


def get_retrieval_service(
    db: DbSession,
    embeddings: Annotated[EmbeddingClient, Depends(get_embedding_client)],
    vector_store: Annotated[VectorStore, Depends(get_vector_store)],
) -> RetrievalService:
    return RetrievalService(db, embeddings, vector_store)


def get_chat_service(
    retrieval: Annotated[RetrievalService, Depends(get_retrieval_service)],
    chat: Annotated[ChatClient, Depends(get_chat_client)],
) -> ChatService:
    return ChatService(retrieval, chat)


KbService = Annotated[KnowledgeBaseService, Depends(get_kb_service)]
DoService = Annotated[DocumentService, Depends(get_document_service)]
ProcessingService = Annotated[
    DocumentProcessingService, Depends(get_processing_service)
]
RetrievalSvc = Annotated[RetrievalService, Depends(get_retrieval_service)]

ChatSvc = Annotated[ChatService, Depends(get_chat_service)]


def get_current_user(
    db: DbSession, token: Annotated[str, Depends(oauth2_scheme)]
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="登录状态无效或过期",
        headers={"WWW-Authenticate": "Bearer"},
    )

    user_id = decode_access_token(token)
    if user_id is None:
        raise credentials_error
    user = db.get(User, user_id)
    if user is None:
        raise credentials_error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
