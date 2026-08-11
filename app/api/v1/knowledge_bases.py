from fastapi import APIRouter, status

from app.api.deps import CurrentUser, KbService
from app.schemas.knowledge_base import KnowledgeBaseCreate, KnowledgeBaseRead

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])


@router.post("", response_model=KnowledgeBaseRead, status_code=status.HTTP_201_CREATED)
def create_knowledge_base(
    payload: KnowledgeBaseCreate,
    current_user: CurrentUser,
    service: KbService,
):
    return service.create(current_user.id, payload)


@router.get("", response_model=list[KnowledgeBaseRead])
def list_knowledge_bases(current_user: CurrentUser, service: KbService):
    return service.list_for_owner(current_user.id)


@router.get("/{kb_id}", response_model=KnowledgeBaseRead)
def get_knowledge_base(kb_id: str, current_user: CurrentUser, service: KbService):
    return service.get_owned(kb_id, current_user.id)
