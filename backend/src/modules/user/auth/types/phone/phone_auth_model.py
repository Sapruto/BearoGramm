from pydantic import Field
from typing import Literal

from ...core.base.base_auth import BaseAuth
from ...core.models.enums.auth_type import AuthType


class PhoneAuthModel(BaseAuth):
    auth_type: Literal[AuthType.PHONE] = AuthType.PHONE

    phone_number: str = Field()

    def get_identifier(self) -> str:
        return str(self.phone_number)
