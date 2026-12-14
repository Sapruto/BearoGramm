from typing import Any, Dict
from pydantic import BaseModel, Field
from enum import Enum


class SetupProfileTokenFields(str, Enum):
    JTI = "jti"
    USER_IDENTIFIER = "user_identifier"
    TOKEN = "token"
    EXPIRES_AT = "expires_at"
    USED = "used"
    EXTRA_CLAIMS = "extra_claims"


class SetupProfileTokenEntity(BaseModel):
    jti: str
    user_identifier: str
    token: str
    expires_at: str
    used: bool = False
    extra_claims: Dict[str, Any] = Field(default_factory=dict)
