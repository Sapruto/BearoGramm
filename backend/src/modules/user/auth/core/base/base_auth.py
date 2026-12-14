from abc import ABC, abstractmethod
from pydantic import BaseModel
from ..models.enums.auth_type import AuthType


class BaseAuth(ABC, BaseModel):
    auth_type: AuthType

    @abstractmethod
    def get_identifier(self) -> str:
        pass
