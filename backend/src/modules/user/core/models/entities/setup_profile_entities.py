from typing import Optional, Dict, Any

from pydantic import BaseModel
from enum import Enum


class SetupProfileTokenFields(str, Enum):
    JTI = "jti"
    USER_IDENTIFIER = "user_identifier"
    TOKEN = "token"
    EXPIRES_AT = "expires_at"
    USED = "used"


class SetupProfileTokenEntity(BaseModel):
    jti: str
    user_identifier: str
    token: str
    expires_at: str
    used: bool = False
    extra_claims: Optional[Dict[str, Any]]
