"""Add sms_config table

Revision ID: 004
Revises: 003
Create Date: 2027-01-01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if not inspector.has_table("sms_config"):
        op.create_table(
            "sms_config",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("endpoint", sa.String(512), nullable=False),
            sa.Column("appcode_encrypted", sa.String(512), nullable=True),
            sa.Column("content_template", sa.Text(), nullable=False),
            sa.Column("code_length", sa.Integer(), nullable=False, server_default=sa.text("6")),
            sa.Column("code_ttl_seconds", sa.Integer(), nullable=False, server_default=sa.text("300")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                      server_default=sa.text("now()")),
            sa.PrimaryKeyConstraint("id"),
        )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if inspector.has_table("sms_config"):
        op.drop_table("sms_config")
