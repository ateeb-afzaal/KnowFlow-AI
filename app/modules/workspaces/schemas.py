from datetime import datetime
from pydantic import field_validator
from pydantic import BaseModel, Field, ConfigDict



class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Workspace name cannot be empty")

        return value


class WorkspaceUpdate(BaseModel):
    name : str | None = Field(default=None, min_length=1, max_length=150)
    description : str | None = None 
    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Workspace name cannot be null")

        value = value.strip()

        if not value:
            raise ValueError("Workspace name cannot be empty")

        return value
   

class WorkspaceResponse(BaseModel):
    id : int
    name : str
    description : str | None
    created_at : datetime
    model_config = ConfigDict(from_attributes=True)


