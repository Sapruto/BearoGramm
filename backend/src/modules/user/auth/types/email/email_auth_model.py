from typing import Literal

from ...core.base.base_auth import BaseAuth
from ...core.models.enums.auth_type import AuthType


class EmailAuthModel(BaseAuth):
    auth_type: Literal[AuthType.EMAIL] = AuthType.EMAIL

    email: str

    def get_identifier(self) -> str:
        return str(self.email)
