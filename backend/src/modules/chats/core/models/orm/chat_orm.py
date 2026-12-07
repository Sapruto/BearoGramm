from sqlalchemy import DateTime, Index, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import Base
from uuid import uuid4
from datetime import datetime, timezone
from typing import List

from src.modules.chats.reading.models.orm.chat_reading_orm import ChatReadingORM
from src.modules.chats.core.chat_types import ChatType


class ChatORM(Base):
    __tablename__ = "chats"

    uuid: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    chat_type: Mapped[ChatType] = mapped_column(
        Enum(
            ChatType,
            name="chat_type",
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    last_message_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    read_states: Mapped[List[ChatReadingORM]] = relationship(
        "ChatReadingORM",
        back_populates="chat",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    messages: Mapped[List["MessageORM"]] = relationship(
        "MessageORM",
        back_populates="chat",
        lazy="selectin",
        cascade="all, delete-orphan",
        order_by="MessageORM.created_at.desc()",
    )

    __table_args__ = (Index("idx_chats_type", "chat_type"),)
