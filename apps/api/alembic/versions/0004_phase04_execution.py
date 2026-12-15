"""Phase 04 workflow release schema.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-15 00:00:00 UTC
"""
from alembic import op
from techlit_api import models  # noqa: F401
from techlit_api.database import Base

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(
        bind=bind, tables=[Base.metadata.tables["workflow_release"]]
    )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.tables["workflow_release"].drop(bind=bind, checkfirst=True)
