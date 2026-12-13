from pydantic import BaseModel, ConfigDict, Field
from enum import Enum

from .auth_type import AuthType
from .base_auth import BaseAuth


class AuthFields(str, Enum):
    UUID = "uuid"
    USER_UUID = "user_uuid"
    AUTH_TYPE = "auth_type"
    IDENTIFIER = "identifier"
    AUTH_PAYLOAD = "auth_payload"

    def __str__(self) -> str:
        return self.value


class AuthEntity(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_uuid: str
    auth_type: AuthType
    identifier: str
    auth_payload: BaseAuth = Field(default_factory=dict)
