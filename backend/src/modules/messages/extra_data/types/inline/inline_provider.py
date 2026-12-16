from typing import Any, Dict, Optional

from .inline_creator import InlineKeyboardCreator
from .inline_data import InlineKeyboardExtraData
from ...core.base.extra_data_provider import ExtraDataProvider
from ...core.models.enums.extra_data_type import ExtraDataType


class InlineKeyboardProvider(ExtraDataProvider[InlineKeyboardExtraData, InlineKeyboardCreator]):
    def get_extra_data_type(self) -> ExtraDataType:
        return ExtraDataType.INLINE_KEYBOARD

    async def from_creator(self, creator: InlineKeyboardCreator) -> InlineKeyboardExtraData:
        return InlineKeyboardExtraData(buttons=list(creator.buttons))

    async def prepare_to_public(
        self, entity: InlineKeyboardExtraData, viewer_uuid: Optional[str] = None
    ) -> Dict[str, Any]:
        return entity.model_dump(mode="json")

    async def prepare_to_private(self, entity: InlineKeyboardExtraData) -> Dict[str, Any]:
        return entity.model_dump(mode="json")

    async def from_private(self, raw: Dict[str, Any]) -> InlineKeyboardExtraData:
        return InlineKeyboardExtraData.model_validate(raw)
