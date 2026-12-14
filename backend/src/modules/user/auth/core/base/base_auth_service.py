from abc import ABC, abstractmethod
from typing import Generic, TypeVar
from enum import Enum

from ...core.base.base_auth import BaseAuth
from ...core.models.enums.auth_type import AuthType
from ...core.repositories.verify_redis_repository import VerifyEntity

AuthTypeModel = TypeVar("AuthTypeModel", bound=BaseAuth)
VerifyModel = TypeVar("VerifyModel", bound=VerifyEntity)


class PurposeType(str, Enum):
    LOGIN = "login"
    VERIFY = "verify"

    def __str__(self):
        return self.value


class BaseAuthService(ABC, Generic[AuthTypeModel, VerifyModel]):
    @abstractmethod
    def get_type(self) -> AuthType:
        pass

    @abstractmethod
    async def initiate(self, model: AuthTypeModel, purpose: PurposeType) -> bool:
        pass

    @abstractmethod
    async def complete(self, verify_data: VerifyModel) -> bool:
        pass
