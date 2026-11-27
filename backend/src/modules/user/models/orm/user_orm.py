from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, DateTime

from typing import List, Optional
from uuid import uuid4
from datetime import datetime, timezone


class UserORM(Base):
    __tablename__ = "users"

    uuid: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    username: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, unique=True)
    email: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    phone_number_encrypted: Mapped[str] = mapped_column(String(512), nullable=True)
    phone_number_hash: Mapped[str] = mapped_column(
        String(64), nullable=True, index=True
    )
    phone_number_mask: Mapped[str] = mapped_column(String(20), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )

    messages: Mapped[List["MessageORM"]] = relationship(
        "MessageORM",
        back_populates="user",
        lazy="selectin",
        cascade="all, delete-orphan",
        foreign_keys="MessageORM.user_uuid"
    )

    profile_customs: Mapped[List["ProfileCustomORM"]] = relationship(
        "ProfileCustomORM",
        back_populates="user",
        lazy="selectin",
        foreign_keys="[ProfileCustomORM.user_uuid]"
    )
