from typing import Annotated, Union

from pydantic import Field, TypeAdapter

from .auth_type_registry import AuthTypeRegistry
from ...types.phone.phone_auth_creator import PhoneAuthCreator
from ...types.phone.phone_auth_mapper import PhoneAuthMapper
from ...types.phone.phone_auth_service import PhoneAuthService
from ...types.phone.phone_auth_model import PhoneAuthModel

_global_registry: AuthTypeRegistry | None = None


def get_global_registry() -> AuthTypeRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = _build_registry()
    return _global_registry


def _build_registry() -> AuthTypeRegistry:
    registry = AuthTypeRegistry()
    registry.register(PhoneAuthMapper(), PhoneAuthService())
    return registry


def reset_global_registry() -> None:
    global _global_registry
    _global_registry = None

AuthPayload = Annotated[
    Union[PhoneAuthModel],
    Field(discriminator="auth_type"),
]

AuthCreator = Annotated[
    Union[PhoneAuthCreator],
    Field(discriminator="auth_type"),
]

AuthCreatorAdapter = TypeAdapter(AuthCreator)
