from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, ConfigDict

from ..models.enums.auth_type import AuthType


class BaseAuthCreatorModel(BaseModel, ABC):
    model_config = ConfigDict(frozen=True, extra="forbid")

    auth_type: AuthType

    @abstractmethod
    def get_identifier(self) -> str:
        pass

    @abstractmethod
    def to_auth(self):
        pass

    @abstractmethod
    def build_payload(self, purpose: str) -> dict[str, Any]:
        pass

    @abstractmethod
    def verify(self, stored_payload: dict[str, Any]) -> bool:
        pass
