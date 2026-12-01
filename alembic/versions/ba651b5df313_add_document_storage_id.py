"""Add storage ID to documents.

Revision ID: ba651b5df313
Revises: 47934f8a46c1
"""

from alembic import op
import sqlalchemy as sa

revision = "ba651b5df313"
down_revision = "47934f8a46c1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column(
            "storage_id",
            sa.String(length=64),
            nullable=False,
        ),
    )

    op.create_unique_constraint(
        "uq_documents_storage_id",
        "documents",
        ["storage_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_documents_storage_id",
        "documents",
        type_="unique",
    )

    op.drop_column("documents", "storage_id")