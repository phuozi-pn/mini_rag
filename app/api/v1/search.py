from fastapi import APIRouter

from app.api.deps import CurrentUser, RetrievalSvc
from app.schemas.search import SearchHitRead, SearchRequest, SearchResponse

router = APIRouter(tags=["search"])


@router.post("/knowledge-bases/{kb_id}/search", response_model=SearchResponse)
def search_knowledge_base(
    kb_id: str,
    payload: SearchRequest,
    current_user: CurrentUser,
    service: RetrievalSvc,
):
    hits = service.search(
        kb_id=kb_id,
        owner_id=current_user.id,
        query=payload.query,
        top_k=payload.top_k,
    )
    return SearchResponse(
        query=payload.query,
        hits=[SearchHitRead.model_validate(hit) for hit in hits],
    )
