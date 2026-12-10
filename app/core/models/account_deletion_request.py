from sqlalchemy import ForeignKey, Index, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from .base_models import Base, BaseModel


class AccountDeletionRequest(BaseModel, Base):
    __tablename__ = "account_deletion_requests"
    __table_args__ = (
        Index(
            "uq_account_deletion_requests_pending_requester",
            "requester_id_snapshot",
            unique=True,
            postgresql_where=text("status = 'requested'"),
        ),
    )

    requester_user_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    requester_id_snapshot: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="requested", server_default="requested"
    )
