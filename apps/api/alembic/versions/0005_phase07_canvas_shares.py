"""Phase 07 Canvas and share schema.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-15 00:00:00 UTC
"""
from alembic import op
from techlit_api import models  # noqa: F401
from techlit_api.database import Base

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

_NEW_TABLES = ["canvas_graph", "canvas_execution", "asset_share"]


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, tables=[Base.metadata.tables[name] for name in _NEW_TABLES])


def downgrade() -> None:
    bind = op.get_bind()
    for name in reversed(_NEW_TABLES):
        Base.metadata.tables[name].drop(bind=bind, checkfirst=True)
