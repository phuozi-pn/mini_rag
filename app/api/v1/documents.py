from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, UploadFile, status

from app.api.deps import CurrentUser, DoService, ProcessingService
from app.schemas.document import ChunkRead, DocumentRead

router = APIRouter(tags=["documents"])


@router.post(
    "/knowledge-bases/{kb_id}/documents",
    response_model=DocumentRead,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_document(
    kb_id: str,
    current_user: CurrentUser,
    service: DoService,
    processing: ProcessingService,
    background_tasks: BackgroundTasks,
    file: Annotated[UploadFile, File()],
):
    content = await file.read()
    document = service.upload(
        kb_id=kb_id,
        owner_id=current_user.id,
        filename=file.filename or "unnamed",
        content=content,
    )
    background_tasks.add_task(processing.process, document.id)
    return document


@router.get("/knowledge-bases/{kb_id}/documents", response_model=list[DocumentRead])
def list_documents(kb_id: str, current_user: CurrentUser, service: DoService):
    return service.list_in_kb(kb_id, current_user.id)


@router.get("/documents/{document_id}", response_model=DocumentRead)
def get_document(document_id: str, current_user: CurrentUser, service: DoService):
    return service.get_owned(document_id, current_user.id)


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str, current_user: CurrentUser, service: DoService):
    service.delete(document_id, current_user.id)


@router.post(
    "/documents/{document_id}/retry",
    response_model=DocumentRead,
    status_code=status.HTTP_202_ACCEPTED,
)
def retry_document(
    document_id: str,
    current_user: CurrentUser,
    service: DoService,
    processing: ProcessingService,
    background_tasks: BackgroundTasks,
):
    document = service.reset_for_retry(document_id, current_user.id)
    background_tasks.add_task(processing.process, document.id)
    return document


@router.get("/documents/{document_id}/chunks", response_model=list[ChunkRead])
def list_document_chunks(
    document_id: str, current_user: CurrentUser, service: DoService
):
    return service.list_chunks(document_id, current_user.id)
