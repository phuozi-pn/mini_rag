from sqlalchemy.orm import Session

from app.domain.exceptions import NotFoundError
from app.infrastructure.db.models import KnowledgeBase
from app.schemas.knowledge_base import KnowledgeBaseCreate


class KnowledgeBaseService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def create(self, owner_id: str, payload: KnowledgeBaseCreate) -> KnowledgeBase:
        kb = KnowledgeBase(
            owner_id=owner_id,
            name=payload.name,
            description=payload.description,
        )
        self._db.add(kb)
        self._db.commit()
        self._db.refresh(kb)
        return kb

    def list_for_owner(self, owner_id: str) -> list[KnowledgeBase]:
        return (
            self._db.query(KnowledgeBase)
            .filter(KnowledgeBase.owner_id == owner_id)
            .order_by(KnowledgeBase.created_at.desc())
            .all()
        )

    def get_owned(self, kb_id: str, owner_id: str) -> KnowledgeBase:
        kb = self._db.get(KnowledgeBase, kb_id)
        if kb is None or kb.owner_id != owner_id:
            raise NotFoundError("知识库不存在")
        return kb
