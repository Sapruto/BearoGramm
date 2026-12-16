from typing import List, Literal, Optional

from pydantic import Field

from ...core.base.extra_data_creator import BaseExtraDataCreator
from ...core.models.enums.extra_data_type import ExtraDataType


class MediaCreator(BaseExtraDataCreator):
    extra_data_type: Literal[ExtraDataType.MEDIA] = ExtraDataType.MEDIA
    media_uuids: List[str] = Field(default_factory=list)
    caption: Optional[str] = None
