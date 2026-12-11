from typing import Annotated, Literal, Union, Dict, List, Optional
from pydantic import Field, ConfigDict

from src.modules.messages.models.enums.extra_data_type import ExtraDataType

from src.modules.media.core.services.media_resolver import MediaModel

from .base import BaseExtraData
from .poll.poll_data import PollExtraData


class InlineKeyboardExtraData(BaseExtraData):
    extra_data_type: Literal[ExtraDataType.INLINE_KEYBOARD] = ExtraDataType.INLINE_KEYBOARD
    rows: List[List[Dict]] = Field(default_factory=list)
    # WHAT TAK NADO EPTA: [[{"text": "...", ...}], ...]

    @classmethod
    def sensitive_fields(cls) -> List[str]:
        return ["rows"]


class EmbedExtraData(BaseExtraData):
    extra_data_type: Literal[ExtraDataType.EMBED] = ExtraDataType.EMBED
    url: str
    title: Optional[str] = None
    description: Optional[str] = None
    image: Optional[str] = None

    @classmethod
    def sensitive_fields(cls) -> list[str]:
        return ["title", "description"]


class MediaExtraData(MediaModel, BaseExtraData, media={"media_uuids": "attachments"}):
    model_config = ConfigDict(extra="allow")

    extra_data_type: Literal[ExtraDataType.MEDIA] = ExtraDataType.MEDIA
    media_uuids: List[str]


ExtraData = Annotated[
    Union[
        PollExtraData,
        InlineKeyboardExtraData,
        EmbedExtraData,
        MediaExtraData,
    ],
    Field(discriminator="extra_data_type"),
]
