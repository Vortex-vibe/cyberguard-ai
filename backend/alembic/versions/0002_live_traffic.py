"""Add live_traffic table (real HTTP requests analysed live).

Revision ID: 0002
Revises: 0001
"""
from alembic import op

from app import models  # noqa: F401
from app.database.session import Base

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    table = Base.metadata.tables["live_traffic"]
    table.create(bind=bind, checkfirst=True)
    for index in table.indexes:
        if index.name:
            index.create(bind=bind, checkfirst=True)


def downgrade() -> None:
    op.drop_table("live_traffic")
