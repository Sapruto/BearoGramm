import secrets
from typing import Any, Literal

from pydantic import field_validator

from ...core.base.base_auth_creator import BaseAuthCreatorModel
from ...core.models.enums.auth_type import AuthType
from .phone_auth_model import PhoneAuthModel

from src.core.settings import Settings


class PhoneAuthCreator(BaseAuthCreatorModel):
    auth_type: Literal[AuthType.PHONE] = AuthType.PHONE
    phone_number: str
    credential: str = ""

    def _generate_code(self, length: int = Settings.PHONE.CODE_LENGTH) -> str:
        return "".join(str(secrets.randbelow(10)) for _ in range(length))

    @field_validator("phone_number")
    @classmethod
    def _normalize_phone(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("phone_number must not be empty")
        return v

    def get_identifier(self) -> str:
        return self.phone_number

    def to_auth(self) -> PhoneAuthModel:
        return PhoneAuthModel(auth_type=self.auth_type, phone_number=self.phone_number)

    def build_payload(self, purpose: str) -> dict[str, Any]:
        generated = self.credential or self._generate_code()
        return {"credential": generated, "purpose": purpose}

    def verify(self, stored_payload: dict[str, Any]) -> bool:
        stored = stored_payload.get("credential")
        if not isinstance(stored, str) or not isinstance(self.credential, str):
            return False
        return secrets.compare_digest(stored, self.credential.strip())
