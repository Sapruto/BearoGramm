from typing import Annotated, Union

from pydantic import Field

from .auth_type_registry import AuthTypeRegistry

from ...types.phone.phone_auth_mapper import PhoneAuthMapper


_global_registry: AuthTypeRegistry | None = None


def get_global_registry() -> AuthTypeRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = _build_registry()
    return _global_registry


def _build_registry() -> AuthTypeRegistry:
    registry = AuthTypeRegistry()
    registry.register(PhoneAuthMapper())
    return registry


def reset_global_registry() -> None:
    global _global_registry
    _global_registry = None


AuthPayload = Annotated[
    Union[PhoneAuthMapper],
    Field(discriminator="auth_type"),
]
