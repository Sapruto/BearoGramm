from typing import Any, Dict, TypeVar

from ..base.base_auth import BaseAuth
from ..base.base_auth_mapper import BaseAuthMapper
from ..base.base_auth_service import BaseAuthService
from ..models.enums.auth_type import AuthType


class AuthTypeNotRegisteredError(LookupError):
    def __init__(self, auth_type: AuthType) -> None:
        self.auth_type = auth_type
        super().__init__(f"No auth mapper/service registered for auth_type={auth_type!r}")


class AuthTypeAlreadyRegisteredError(ValueError):
    def __init__(self, auth_type: AuthType) -> None:
        self.auth_type = auth_type
        super().__init__(f"Auth mapper/service for auth_type={auth_type!r} is already registered")


AuthModelT = TypeVar("AuthModelT", bound=BaseAuth)


class AuthTypeRegistry:
    def __init__(self) -> None:
        self._mappers: Dict[AuthType, BaseAuthMapper[Any]] = {}
        self._services: Dict[AuthType, BaseAuthService[Any]] = {}

    def register(
        self,
        mapper: BaseAuthMapper[Any],
        service: BaseAuthService[Any],
    ) -> None:
        auth_type = mapper.get_type()
        if service.get_type() != auth_type:
            raise ValueError(
                f"mapper/service auth_type mismatch: "
                f"mapper={auth_type!r}, service={service.get_type()!r}"
            )
        if auth_type in self._mappers or auth_type in self._services:
            raise AuthTypeAlreadyRegisteredError(auth_type)
        self._mappers[auth_type] = mapper
        self._services[auth_type] = service

    def is_registered(self, auth_type: AuthType) -> bool:
        return auth_type in self._mappers

    def get_mapper(self, auth_type: AuthType) -> BaseAuthMapper[Any]:
        try:
            return self._mappers[auth_type]
        except KeyError:
            raise AuthTypeNotRegisteredError(auth_type) from None

    def get_service(self, auth_type: AuthType) -> BaseAuthService[Any]:
        try:
            return self._services[auth_type]
        except KeyError:
            raise AuthTypeNotRegisteredError(auth_type) from None
