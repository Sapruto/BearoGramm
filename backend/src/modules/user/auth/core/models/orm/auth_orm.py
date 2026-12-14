from typing import Any, Dict

from sqlalchemy import Enum as SAEnum, ForeignKey, String, PrimaryKeyConstraint, Integer, Boolean, text, JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base
from ..enums.auth_type import AuthType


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
        SAEnum(AuthType, name="auth_type_enum", values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    identifier: Mapped[str] = mapped_column(String(255), nullable=False)
    auth_payload: Mapped[Dict[str, Any]] = mapped_column(
        JSONB().with_variant(JSON(), "sqlite"),
        nullable=False,
        default=dict,
    )
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
