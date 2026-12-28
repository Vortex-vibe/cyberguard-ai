"""Initial schema: all CyberGuard AI tables.

Creates exactly the SQLAlchemy metadata schema (roles, users,
analysis_sessions, traffic_records, predictions, anomaly_results,
security_events, investigations, investigation_notes, notifications,
reports, model_versions, audit_logs) via op.create_table per table,
including columns, foreign keys, unique constraints and indexes.

Revision ID: 0001
Revises:
Create Date: 2026-12-22
"""
from alembic import op

from app import models  # noqa: F401  (register tables)
from app.database.session import Base

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    for table in Base.metadata.sorted_tables:
        # Column copies carry type, primary key, foreign keys, unique and
        # index flags, so this reproduces the metadata schema exactly.
        op.create_table(table.name, *[c.copy() for c in table.columns])
        for index in table.indexes:
            if index.name:
                index.create(bind=bind, checkfirst=True)


def downgrade() -> None:
    for table in reversed(Base.metadata.sorted_tables):
        op.drop_table(table.name)
