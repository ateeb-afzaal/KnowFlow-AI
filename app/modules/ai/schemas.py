from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    response: str


class WorkspaceSuggestionRequest(BaseModel):
    description: str = Field(min_length=10, max_length=2000)


class WorkspaceSuggestion(BaseModel):
    workspace_name: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=10, max_length=500)
    suggested_categories: list[str] = Field(min_length=2, max_length=6)


class WorkspaceSuggestionResponse(BaseModel):
    suggestion: WorkspaceSuggestion