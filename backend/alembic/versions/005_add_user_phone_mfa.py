"""Add phone and mfa_method to users

Revision ID: 005
Revises: 004
Create Date: 2027-01-01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    cols = {c["name"] for c in inspector.get_columns("users")}

    if "phone" not in cols:
        op.add_column("users", sa.Column("phone", sa.String(32), nullable=True))

    if "mfa_method" not in cols:
        op.add_column(
            "users",
            sa.Column("mfa_method", sa.String(16), nullable=False, server_default=sa.text("'none'")),
        )
        # Backfill: users with an enabled OTP device → 'otp' (preserve current behaviour).
        op.execute(
            "UPDATE users SET mfa_method = 'otp' "
            "WHERE id IN (SELECT user_id FROM otp_devices WHERE enabled = TRUE)"
        )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    cols = {c["name"] for c in inspector.get_columns("users")}
    if "mfa_method" in cols:
        op.drop_column("users", "mfa_method")
    if "phone" in cols:
        op.drop_column("users", "phone")
