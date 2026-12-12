from typing import Optional

from pydantic import BaseModel, Field

from ..entities.user_entity import UserEntity


class SendCodeResponse(BaseModel):
    success: bool = Field(
        default=True,
        description="Indicates whether the verification code was sent",
    )


class VerifyCodeResponse(BaseModel):
    token: Optional[str] = Field(
        default=None,
        description="JWT session token",
    )
    user: Optional[UserEntity] = Field(
        default=None,
    )
    just_created: bool = Field(
        default=False,
        description="True when the user and profile were created in this request",
    )
    requires_profile_setup: bool = Field(
        default=False,
        description="True when the user must complete initial profile setup",
    )
