"""add workspace owner

Revision ID: 4109fc323054
Revises: 6336effa919b
Create Date: 2026-11-06 09:38:32.142374

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '4109fc323054'
down_revision: Union[str, Sequence[str], None] = '6336effa919b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "workspaces",
        sa.Column("owner_id", sa.Integer(), nullable=True)
    )

    op.create_index(
        "ix_workspaces_owner_id",
        "workspaces",
        ["owner_id"],
        unique=False
    )

    op.create_foreign_key(
        "fk_workspaces_owner_id_users",
        "workspaces",
        "users",
        ["owner_id"],
        ["id"]
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_workspaces_owner_id_users",
        "workspaces",
        type_="foreignkey"
    )

    op.drop_index(
        "ix_workspaces_owner_id",
        table_name="workspaces"
    )

    op.drop_column(
        "workspaces",
        "owner_id"
    )
