"""Phase 02 Elements and Assets schema.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-15 00:00:00 UTC
"""
from alembic import op
from techlit_api import models  # noqa: F401
from techlit_api.database import Base

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

_NEW_TABLES = [
    "folder",
    "element",
    "element_version",
    "asset",
    "asset_version",
    "element_media",
    "favorite",
    "rights_record",
    "import_job",
    "export_job",
]


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, tables=[Base.metadata.tables[name] for name in _NEW_TABLES])


def downgrade() -> None:
    bind = op.get_bind()
    for name in reversed(_NEW_TABLES):
        Base.metadata.tables[name].drop(bind=bind, checkfirst=True)
