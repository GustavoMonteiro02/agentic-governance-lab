"""create app_records

Revision ID: 0001_create_app_records
Revises:
Create Date: 2026-06-16
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_create_app_records"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "app_records",
        sa.Column("record_id", sa.String(length=64), primary_key=True),
        sa.Column("kind", sa.String(length=80), nullable=False),
        sa.Column("external_id", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
    )
    op.create_index("ix_app_records_kind", "app_records", ["kind"])
    op.create_index("ix_app_records_external_id", "app_records", ["external_id"])


def downgrade():
    op.drop_index("ix_app_records_external_id", table_name="app_records")
    op.drop_index("ix_app_records_kind", table_name="app_records")
    op.drop_table("app_records")
