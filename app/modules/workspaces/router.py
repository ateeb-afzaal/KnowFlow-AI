from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.modules.users.models import User
from app.modules.workspaces.crud import (
    create_workspace,
    delete_workspace,
    get_workspace_by_id,
    get_workspaces,
    update_workspace,
)
from app.modules.workspaces.schemas import (
    WorkspaceCreate,
    WorkspaceResponse,
    WorkspaceUpdate,
)

router = APIRouter(
    prefix="/workspaces",
    tags=["Workspaces"]
)


@router.post(
    "",
    response_model=WorkspaceResponse,
    status_code=status.HTTP_201_CREATED
)
def create_workspace_endpoint(
    body: WorkspaceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_workspace(db, body, current_user.id)


@router.get("", response_model=list[WorkspaceResponse])
def list_workspaces(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_workspaces(db, current_user.id)


@router.get(
    "/{workspace_id}",
    response_model=WorkspaceResponse
)
def read_workspace(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workspace = get_workspace_by_id(db, workspace_id, current_user.id)

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    return workspace


@router.patch(
    "/{workspace_id}",
    response_model=WorkspaceResponse
)
def update_workspace_endpoint(
    workspace_id: int,
    workspace_update: WorkspaceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workspace = update_workspace(
        db,
        workspace_id,
        workspace_update,
        current_user.id,
    )

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    return workspace


@router.delete(
    "/{workspace_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_workspace_endpoint(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deleted = delete_workspace(db, workspace_id, current_user.id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )
