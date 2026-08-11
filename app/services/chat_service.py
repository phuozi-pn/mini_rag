import logging

from app.core.config import settings
from app.domain.answering import (
    NO_CONTENT_ANSWER,
    SYSTEM_PROMPT,
    Answer,
    build_user_prompt,
)
from app.domain.ports import ChatClient
from app.services.retrieval_service import RetrievalService

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(
        self,
        retrieval: RetrievalService,
        chat: ChatClient,
    ) -> None:
        self._retrieval = retrieval
        self._chat = chat

    def ask(
        self,
        kb_id: str,
        owner_id: str,
        question: str,
        top_k: int | None = None,
    ) -> Answer:

        chunks = self._retrieval.search(
            kb_id=kb_id,
            owner_id=owner_id,
            top_k=top_k,
            query=question,
        )
        if not chunks:
            logger.info(
                "搜索无结果，跳过大模型调用 kb_id=%s, owner_id=%s, question=%s",
                kb_id,
                owner_id,
                question,
            )

            return Answer(
                question=question,
                content=NO_CONTENT_ANSWER,
                citations=[],
            )
        prompt, used = build_user_prompt(
            question, chunks, settings.chat_max_context_chars
        )
        content = self._chat.complete(SYSTEM_PROMPT, prompt)
        return Answer(
            question=question,
            content=content,
            citations=used,
        )
