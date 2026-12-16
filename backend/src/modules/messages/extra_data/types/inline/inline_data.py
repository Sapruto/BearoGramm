from typing import Any, Dict, List, Literal

from pydantic import Field

from ...core.base.extra_data import BaseExtraData
from ...core.models.enums.extra_data_type import ExtraDataType


class InlineKeyboardExtraData(BaseExtraData):
    extra_data_type: Literal[ExtraDataType.INLINE_KEYBOARD] = ExtraDataType.INLINE_KEYBOARD
    buttons: List[Dict[str, Any]] = Field(default_factory=list)

    @classmethod
    def sensitive_fields(cls) -> List[str]:
        return []
