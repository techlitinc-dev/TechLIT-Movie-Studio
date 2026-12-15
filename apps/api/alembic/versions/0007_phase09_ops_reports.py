"""Phase 09 operations report schema.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-15 00:00:00 UTC
"""
from alembic import op
from techlit_api import models  # noqa: F401
from techlit_api.database import Base

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(
        bind=bind, tables=[Base.metadata.tables["ops_report"]]
    )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.tables["ops_report"].drop(bind=bind, checkfirst=True)
