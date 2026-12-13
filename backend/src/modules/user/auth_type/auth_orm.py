from typing import Any, Dict

from sqlalchemy import Enum, ForeignKey, String, PrimaryKeyConstraint, Integer
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base
from .auth_type import AuthType


class AuthORM(Base):
    class AuthORM(Base):
        __tablename__ = "auth_methods"
        __table_args__ = (
            PrimaryKeyConstraint("auth_type", "identifier"),
        )

        user_uuid: Mapped[str] = mapped_column(
            String(36),
            ForeignKey("users.uuid", ondelete="CASCADE"),
            nullable=False,
            index=True,
        )
        auth_type: Mapped[AuthType] = mapped_column(
            Enum(AuthType, name="auth_type", values_callable=lambda e: [m.value for m in e]),
            nullable=False,
        )
        identifier: Mapped[str] = mapped_column(String(255), nullable=False)
        auth_payload: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

        schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
