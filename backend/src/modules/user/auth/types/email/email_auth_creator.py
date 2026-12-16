import secrets
from typing import Any, Literal

from pydantic import field_validator

from ...core.base.base_auth_creator import BaseAuthCreatorModel
from ...core.models.enums.auth_type import AuthType
from .email_auth_model import EmailAuthModel

from src.core.settings import Settings


class EmailAuthCreator(BaseAuthCreatorModel):
    auth_type: Literal[AuthType.EMAIL] = AuthType.EMAIL
    email: str
    credential: str = ""

    def _generate_code(self, length: int = Settings.EMAIL.CODE_LENGTH) -> str:
        return "".join(str(secrets.randbelow(10)) for _ in range(length))

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("phone_number must not be empty")
        return v

    def get_identifier(self) -> str:
        return self.email

    def to_auth(self) -> EmailAuthModel:
        return EmailAuthModel(auth_type=self.auth_type, email=self.email)

    def build_payload(self, purpose: str) -> dict[str, Any]:
        generated = self.credential or self._generate_code()
        return {"credential": generated, "purpose": purpose}

    def verify(self, stored_payload: dict[str, Any]) -> bool:
        stored = stored_payload.get("credential")
        if not isinstance(stored, str) or not isinstance(self.credential, str):
            return False
        return secrets.compare_digest(stored, self.credential.strip())
