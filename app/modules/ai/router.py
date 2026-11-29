from fastapi import APIRouter, Depends, HTTPException
from groq import GroqError
from pydantic import ValidationError

from app.core.dependencies import get_current_user
from app.modules.ai.schemas import (
    ChatRequest,
    ChatResponse,
    WorkspaceSuggestionRequest,
    WorkspaceSuggestionResponse,
)
from app.modules.ai.service import generate_response, generate_workspace_suggestion

router = APIRouter(
    prefix="/ai",
    tags=["AI"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    try:
        response = generate_response(request.message)
        return ChatResponse(response=response)
    except GroqError:
        raise HTTPException(
            status_code=502,
            detail="AI service is temporarily unavailable.",
        ) from None

@router.post(
    "/workspace-suggestions",
    response_model=WorkspaceSuggestionResponse,
)
def workspace_suggestions(request: WorkspaceSuggestionRequest):
    try:
        suggestion = generate_workspace_suggestion(request.description)
        return WorkspaceSuggestionResponse(suggestion=suggestion)

    except (GroqError, ValidationError, ValueError):
        raise HTTPException(
            status_code=502,
            detail="Unable to generate workspace suggestions.",
        ) from None