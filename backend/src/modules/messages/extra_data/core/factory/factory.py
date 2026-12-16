from typing import Any, Dict, Optional

from src.modules.messages.extra_data.core.base.extra_data_provider import ExtraDataProvider
from src.modules.messages.extra_data.core.models.enums.extra_data_type import ExtraDataType
from src.modules.messages.extra_data.types.embed.embed_provider import EmbedProvider
from src.modules.messages.extra_data.types.inline.inline_provider import InlineKeyboardProvider
from src.modules.messages.extra_data.types.media.media_provider import MediaProvider
from src.modules.messages.extra_data.types.poll.poll_provider import PollProvider


class ExtraDataProviderNotRegisteredError(LookupError):
    def __init__(self, extra_data_type: ExtraDataType) -> None:
        self.extra_data_type = extra_data_type
        super().__init__(f"No provider registered for extra_data_type={extra_data_type!r}")


class ExtraDataProviderAlreadyRegisteredError(ValueError):
    def __init__(self, extra_data_type: ExtraDataType) -> None:
        self.extra_data_type = extra_data_type
        super().__init__(f"Provider for extra_data_type={extra_data_type!r} is already registered")


class ExtraDataProviderRegistry:
    def __init__(self) -> None:
        self._providers: Dict[ExtraDataType, ExtraDataProvider[Any, Any]] = {}

    def register(self, provider: ExtraDataProvider[Any, Any]) -> None:
        extra_data_type = provider.get_extra_data_type()
        if extra_data_type in self._providers:
            raise ExtraDataProviderAlreadyRegisteredError(extra_data_type)
        self._providers[extra_data_type] = provider

    def is_registered(self, extra_data_type: ExtraDataType) -> bool:
        return extra_data_type in self._providers

    def get(self, extra_data_type: ExtraDataType) -> ExtraDataProvider[Any, Any]:
        try:
            return self._providers[extra_data_type]
        except KeyError:
            raise ExtraDataProviderNotRegisteredError(extra_data_type) from None


_global_registry: Optional[ExtraDataProviderRegistry] = None


def get_extra_data_provider_registry() -> ExtraDataProviderRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = _build_registry()
    return _global_registry


def _build_registry() -> ExtraDataProviderRegistry:
    registry = ExtraDataProviderRegistry()
    registry.register(PollProvider())
    registry.register(InlineKeyboardProvider())
    registry.register(EmbedProvider())
    registry.register(MediaProvider())
    return registry


def reset_extra_data_provider_registry() -> None:
    global _global_registry
    _global_registry = None
