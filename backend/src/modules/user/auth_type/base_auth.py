from abc import ABC, abstractmethod
from pydantic import BaseModel
from typing import Any, Dict

from .auth_type import AuthType


class BaseAuth(ABC, BaseModel):
    auth_type: AuthType

    @abstractmethod
    def get_identifier(self) -> str:
        pass

    @abstractmethod
    def to_payload(self) -> Dict[str, Any]:
        pass
