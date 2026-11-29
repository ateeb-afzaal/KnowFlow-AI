from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.modules.workspaces.models import Workspace



def test_workspace_rollback(db_session: Session):
    workspace = Workspace(
        name="Rollback Test",
        description="Temporary test record"
    )

    db_session.add(workspace)
    db_session.commit()

    assert workspace.id is not None

    statement = select(Workspace).where(
        Workspace.id == workspace.id
    )

    saved_workspace = db_session.execute(
        statement
    ).scalar_one_or_none()

    assert saved_workspace is not None
    assert saved_workspace.name == "Rollback Test"