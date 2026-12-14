import secrets
from typing import Any, Optional

from pydantic import field_validator

from ...core.base.base_auth import BaseAuth
from ...core.base.base_auth_creator import BaseAuthCreatorModel
from ...core.models.enums.auth_type import AuthType
from .phone_auth_model import PhoneAuthModel


class PhoneAuthCreator(BaseAuthCreatorModel):
    phone: str

    CODE_LENGTH = 5

    @field_validator("phone")
    @classmethod
    def _normalize_phone(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("phone must not be empty")
        return v

    def to_auth(self) -> BaseAuth:
        return PhoneAuthModel(auth_type=AuthType.DEFAULT, phone=self.phone)

    def generate_code(self, length: int = CODE_LENGTH) -> str:
        return "".join(str(secrets.randbelow(10)) for _ in range(length))

    def build_payload(self, purpose: str, code: Optional[str] = None) -> dict[str, Any]:
        generated_code = code or self.generate_code()
        return {"code": generated_code, "purpose": purpose}
