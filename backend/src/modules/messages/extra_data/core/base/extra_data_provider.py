from abc import ABC, abstractmethod
from typing import Any, Dict, Generic, Optional, TypeVar

from .extra_data import BaseExtraData
from .extra_data_creator import BaseExtraDataCreator
from ..models.enums.extra_data_type import ExtraDataType

ExtraDataT = TypeVar("ExtraDataT", bound=BaseExtraData)
ExtraDataCreatorT = TypeVar("ExtraDataCreatorT", bound=BaseExtraDataCreator)


class ExtraDataProvider(ABC, Generic[ExtraDataT, ExtraDataCreatorT]):
    @abstractmethod
    def get_extra_data_type(self) -> ExtraDataType:
        pass

    @abstractmethod
    async def from_creator(self, creator: ExtraDataCreatorT) -> ExtraDataT:
        pass

    @abstractmethod
    async def prepare_to_public(
        self, entity: ExtraDataT, viewer_uuid: Optional[str] = None
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def prepare_to_private(self, entity: ExtraDataT) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def from_private(self, raw: Dict[str, Any]) -> ExtraDataT:
        pass

    async def upload_data(
        self, entity: ExtraDataT, context: Optional[Dict[str, Any]] = None
    ) -> ExtraDataT:
        del self, context
        return entity

    async def unload_data(
        self, entity: ExtraDataT, context: Optional[Dict[str, Any]] = None
    ) -> None:
        del self, entity, context
        return None
