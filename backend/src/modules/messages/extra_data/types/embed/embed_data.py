from typing import Any, Dict, List, Literal, Optional

from pydantic import Field

from ...core.base.extra_data import BaseExtraData
from ...core.models.enums.extra_data_type import ExtraDataType


class EmbedExtraData(BaseExtraData):
    extra_data_type: Literal[ExtraDataType.EMBED] = ExtraDataType.EMBED
    title: Optional[str] = None
    description: Optional[str] = None
    url: Optional[str] = None
    image_uuid: Optional[str] = None
    fields: List[Dict[str, Any]] = Field(default_factory=list)

    @classmethod
    def sensitive_fields(cls) -> List[str]:
        return ["title", "description", "fields"]
