"""create account deletion request records

Revision ID: 9b7c1d4e2f60
Revises: 8687c17dfe39
Create Date: 2026-12-08

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "9b7c1d4e2f60"
down_revision: Union[str, Sequence[str], None] = "8687c17dfe39"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "account_deletion_requests",
        sa.Column("requester_user_id", sa.UUID(), nullable=True),
        sa.Column("requester_id_snapshot", sa.UUID(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column(
            "status", sa.String(length=24), server_default="requested", nullable=False
        ),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["requester_user_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_account_deletion_requests_requester_user_id",
        "account_deletion_requests",
        ["requester_user_id"],
        unique=False,
    )
    op.create_index(
        "uq_account_deletion_requests_pending_requester",
        "account_deletion_requests",
        ["requester_id_snapshot"],
        unique=True,
        postgresql_where=sa.text("status = 'requested'"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_account_deletion_requests_pending_requester",
        table_name="account_deletion_requests",
    )
    op.drop_index(
        "ix_account_deletion_requests_requester_user_id",
        table_name="account_deletion_requests",
    )
    op.drop_table("account_deletion_requests")
