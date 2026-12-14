from abc import ABC, abstractmethod
from typing import Generic, TypeVar
from enum import Enum

from .base_auth_creator import BaseAuthCreatorModel
from ..models.enums.auth_type import AuthType
from ..repositories.verify_redis_repository import VerifyEntity

AuthTypeModel = TypeVar("AuthTypeModel", bound=BaseAuthCreatorModel)
VerifyModel = TypeVar("VerifyModel", bound=VerifyEntity)


class PurposeType(str, Enum):
    LOGIN = "login"
    VERIFY = "verify"

    def __str__(self):
        return self.value


class BaseAuthService(ABC, Generic[AuthTypeModel]):
    @abstractmethod
    def get_type(self) -> AuthType:
        pass

    @abstractmethod
    async def initiate(self, model: AuthTypeModel, purpose: PurposeType) -> bool:
        pass

    @abstractmethod
    async def complete(self, model: AuthTypeModel) -> bool:
        pass
