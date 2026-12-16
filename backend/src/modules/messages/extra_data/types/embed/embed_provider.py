from typing import Any, Dict, Optional

from src.modules.media.core.services.media_service import get_media_service

from .embed_creator import EmbedCreator
from .embed_data import EmbedExtraData
from ...core.base.extra_data_provider import ExtraDataProvider
from ...core.models.enums.extra_data_type import ExtraDataType


class EmbedProvider(ExtraDataProvider[EmbedExtraData, EmbedCreator]):
    def __init__(self, media_service=None):
        self._media_service = media_service or get_media_service()

    def get_extra_data_type(self) -> ExtraDataType:
        return ExtraDataType.EMBED

    async def from_creator(self, creator: EmbedCreator) -> EmbedExtraData:
        return EmbedExtraData(
            title=creator.title,
            description=creator.description,
            url=creator.url,
            image_uuid=creator.image_uuid,
            fields=list(creator.fields),
        )

    async def prepare_to_public(
        self, entity: EmbedExtraData, viewer_uuid: Optional[str] = None
    ) -> Dict[str, Any]:
        data = entity.model_dump(mode="json")
        data.pop("image_uuid", None)

        if entity.image_uuid:
            try:
                dto = await self._media_service.get_media(entity.image_uuid)
                data["image"] = dto.model_dump(mode="json")
            except Exception:
                data["image"] = None
        else:
            data["image"] = None

        return data

    async def prepare_to_private(self, entity: EmbedExtraData) -> Dict[str, Any]:
        return entity.model_dump(mode="json")

    async def from_private(self, raw: Dict[str, Any]) -> EmbedExtraData:
        return EmbedExtraData.model_validate(raw)
