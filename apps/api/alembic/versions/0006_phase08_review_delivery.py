"""Phase 08 review, timeline, and delivery schema.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-15 00:00:00 UTC
"""
from alembic import op
from techlit_api import models  # noqa: F401
from techlit_api.database import Base

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

_NEW_TABLES = ["review_comment", "continuity_record", "timeline_revision", "delivery"]


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, tables=[Base.metadata.tables[name] for name in _NEW_TABLES])


def downgrade() -> None:
    bind = op.get_bind()
    for name in reversed(_NEW_TABLES):
        Base.metadata.tables[name].drop(bind=bind, checkfirst=True)
