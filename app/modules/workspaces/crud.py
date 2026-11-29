from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.workspaces.models import Workspace
from app.modules.workspaces.schemas import WorkspaceCreate, WorkspaceUpdate


def create_workspace(
    db: Session,
    workspace: WorkspaceCreate,
    owner_id: int,
) -> Workspace:
    new_workspace = Workspace(
        name=workspace.name,
        description=workspace.description,
        owner_id=owner_id,
    )

    db.add(new_workspace)
    db.commit()
    db.refresh(new_workspace)

    return new_workspace


def get_workspaces(db: Session, owner_id: int) -> list[Workspace]:
    statement = (
        select(Workspace)
        .where(Workspace.owner_id == owner_id)
        .order_by(Workspace.id)
    )
    return list(db.scalars(statement).all())


def get_workspace_by_id(
    db: Session,
    workspace_id: int,
    owner_id: int,
) -> Workspace | None:
    statement = select(Workspace).where(
        Workspace.id == workspace_id,
        Workspace.owner_id == owner_id,
    )
    return db.scalar(statement)


def update_workspace(
    db: Session,
    workspace_id: int,
    workspace_update: WorkspaceUpdate,
    owner_id: int,
) -> Workspace | None:
    workspace = get_workspace_by_id(db, workspace_id, owner_id)
    if workspace is None:
        return None

    update_data = workspace_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(workspace, key, value)

    db.commit()
    db.refresh(workspace)

    return workspace


def delete_workspace(db: Session, workspace_id: int, owner_id: int) -> bool:
    workspace = get_workspace_by_id(db, workspace_id, owner_id)
    if workspace is None:
        return False

    db.delete(workspace)
    db.commit()

    return True
