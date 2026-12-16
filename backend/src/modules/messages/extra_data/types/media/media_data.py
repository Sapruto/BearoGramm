from typing import List, Literal, Optional

from pydantic import Field

from ...core.base.extra_data import BaseExtraData
from ...core.models.enums.extra_data_type import ExtraDataType


class MediaExtraData(BaseExtraData):
    extra_data_type: Literal[ExtraDataType.MEDIA] = ExtraDataType.MEDIA
    media_uuids: List[str] = Field(default_factory=list)
    caption: Optional[str] = None

    @classmethod
    def sensitive_fields(cls) -> List[str]:
        return ["caption"]
