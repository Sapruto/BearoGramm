from typing import Optional

from pydantic import BaseModel, Field

from ..entities.user_entity import UserEntity


class UserDTO(BaseModel):
    token: str = Field(description="JWT session token")
    user: UserEntity = Field()


class VerifyCodeResponse(BaseModel):
    user_dto: Optional[UserDTO] = Field(default=None)

    requires_profile_setup: bool = Field(
        default=False,
        description="True when the user must complete initial profile setup",
    )
    token_to_profile_setup: str = Field(default="")
