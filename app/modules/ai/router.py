from fastapi import APIRouter, Depends, HTTPException
from groq import GroqError

from app.core.dependencies import get_current_user
from app.modules.ai.schemas import ChatRequest, ChatResponse
from app.modules.ai.service import generate_response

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