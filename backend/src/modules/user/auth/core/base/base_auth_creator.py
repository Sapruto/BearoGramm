from abc import ABC, abstractmethod
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict

from ..base.base_auth import BaseAuth


class BaseAuthCreatorModel(BaseModel, ABC):
    model_config = ConfigDict(frozen=True, extra="forbid")

    @abstractmethod
    def to_auth(self) -> BaseAuth:
        pass

    @abstractmethod
    def build_payload(self, purpose: str, code: Optional[str] = None) -> dict[str, Any]:
        pass

    @staticmethod
    def build_expected(code: str, purpose: Optional[str] = None) -> dict[str, Any]:
        expected: dict[str, Any] = {"code": code.strip()}
        if purpose is not None:
            expected["purpose"] = purpose
        return expected
