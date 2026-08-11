from fastapi import APIRouter

from app.api.deps import ChatSvc, CurrentUser
from app.schemas.chat import AnswerResponse, AskRequest, CitationRead

router = APIRouter(tags=["chat"])


@router.post("/knowledge-bases/{kb_id}/ask", response_model=AnswerResponse)
def ask_knowledge_base(
    kb_id: str,
    payload: AskRequest,
    current_user: CurrentUser,
    service: ChatSvc,
):
    answer = service.ask(
        kb_id=kb_id,
        owner_id=current_user.id,
        question=payload.question,
        top_k=payload.top_k,
    )
    return AnswerResponse(
        question=answer.question,
        answer=answer.content,
        citations=[
            CitationRead.model_validate(citation) for citation in answer.citations
        ],
    )
