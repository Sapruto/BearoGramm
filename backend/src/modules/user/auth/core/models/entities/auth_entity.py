from pydantic import BaseModel, ConfigDict, Field
from enum import Enum

from ...registry.factory import AuthPayload
from ..enums.auth_type import AuthType


class AuthFields(str, Enum):
    USER_UUID = "user_uuid"
    AUTH_TYPE = "auth_type"
    IDENTIFIER = "identifier"
    AUTH_PAYLOAD = "auth_payload"

    IS_VERIFY = "is_verify"

    def __str__(self) -> str:
        return self.value


class AuthEntity(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_uuid: str
    auth_type: AuthType
    identifier: str
    auth_payload: AuthPayload = Field(default_factory=AuthPayload)

    is_verify: bool = Field(default=False)
