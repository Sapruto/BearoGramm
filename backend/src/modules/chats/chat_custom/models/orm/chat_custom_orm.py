from sqlalchemy import String, ForeignKey, DateTime, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from datetime import datetime, timezone
from uuid import uuid4

from src.core.database import Base


class ChatCustomORM(Base):
    __tablename__ = "chat_reading"

    uuid: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )

    extra_data_type: Mapped[ExtraDataType] = mapped_column(
        Enum(
            ExtraDataType,
            name="extra_data_type",
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        index=True,
    )

    payload: Mapped[dict] = mapped_column(JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    chat_uuid: Mapped[str] = mapped_column(
        String(36), ForeignKey("chats.uuid", ondelete="CASCADE"), nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc),
    )

    chat: Mapped["ChatORM"] = relationship("ChatORM", back_populates="read_states")

    __table_args__ = (
        UniqueConstraint("chat_uuid", "user_uuid", name="uq_chat_read_state_user"),
        Index("idx_chat_read_states_chat", "chat_uuid"),
        Index("idx_chat_read_states_user", "user_uuid"),
    )
