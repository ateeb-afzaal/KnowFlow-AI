
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.modules.documents.chunk_service import save_document_chunks
from app.modules.documents.models import Document
from app.modules.documents.rag import RAGServiceError, answer_document_question
from app.modules.documents.retrieval import search_document_chunks
from app.modules.documents.schemas import (
    DocumentResponse,
    DocumentSearchRequest,
    DocumentSearchResult,
    RAGAnswerResponse,
    RAGQuestionRequest,
)
from app.modules.documents.service import ALLOWED_TYPES, process_document_upload
from app.modules.documents.storage import delete_document, save_document
from app.modules.users.models import User
from app.modules.workspaces.crud import get_workspace_by_id

router = APIRouter(
    prefix="/workspaces",
    tags=["Documents"],
)


@router.post(
    "/{workspace_id}/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    workspace_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workspace = get_workspace_by_id(
        db, workspace_id, current_user.id
    )

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found",
        )

    filename = Path(
        (file.filename or "").replace("\\", "/")
    ).name

    if not filename or len(filename) > 255:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename.",
        )

    content, _text, chunks = await process_document_upload(file)

    extension = Path(filename).suffix.lower()

    storage_id = save_document(content)

    document = Document(
        workspace_id=workspace_id,
        filename=filename,
        content_type=ALLOWED_TYPES[extension],
        file_size=len(content),
        storage_id=storage_id,
    )

    try:
        db.add(document)
        db.flush()

        save_document_chunks(
            db=db,
            document_id=document.id,
            chunks=chunks,
        )

        db.commit()
        db.refresh(document)

    except Exception:
        db.rollback()
        delete_document(storage_id)
        raise HTTPException(
            status_code=500,
            detail="Failed to process and save document.",
        ) from None
    return document


@router.post(
    "/{workspace_id}/search",
    response_model=list[DocumentSearchResult],
)
def search_workspace_documents(
    workspace_id: int,
    payload: DocumentSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workspace = get_workspace_by_id(
        db,
        workspace_id,
        current_user.id,
    )

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found",
        )

    if not payload.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty.",
        )

    chunks = search_document_chunks(
        db=db,
        workspace_id=workspace_id,
        query=payload.query,
        limit=payload.limit,
    )

    return [
        DocumentSearchResult(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            filename=chunk.document.filename,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
        )
        for chunk in chunks
    ]


@router.post(
    "/{workspace_id}/ask",
    response_model=RAGAnswerResponse,
)
def ask_workspace_question(
    workspace_id: int,
    payload: RAGQuestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workspace = get_workspace_by_id(
        db,
        workspace_id,
        current_user.id,
    )

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found",
        )

    if not payload.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty.",
        )

    try:
        return answer_document_question(
            db=db,
            workspace_id=workspace_id,
            question=payload.question,
        )
    except RAGServiceError:
        raise HTTPException(
            status_code=503,
            detail="The AI service is temporarily unavailable.",
        ) from None