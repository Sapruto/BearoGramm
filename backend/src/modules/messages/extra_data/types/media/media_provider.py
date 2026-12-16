import asyncio
from typing import Any, Dict, List, Optional

from src.core.logger import get_logger
from src.modules.media.core.exceptions import NotFoundError
from src.modules.media.core.services.media_service import get_media_service
from src.modules.media.models.enums import MediaType

from .media_creator import MediaCreator
from .media_data import MediaExtraData
from ...core.base.extra_data_provider import ExtraDataProvider
from ...core.models.enums.extra_data_type import ExtraDataType

logger = get_logger(__name__)


class MediaProvider(ExtraDataProvider[MediaExtraData, MediaCreator]):
    def __init__(self, media_service=None):
        self._media_service = media_service or get_media_service()

    async def _fetch_many(self, uuids: List[str]) -> Dict[str, Any]:
        async def one(u: str):
            try:
                dto = await self._media_service.get_media(u)
                return u, dto.model_dump(mode="json")
            except NotFoundError:
                logger.warning(f"Media not found: {u}")
            except Exception as e:
                logger.error(f"Media resolve failed uuid={u}: {e}")
            return u, None

        results = await asyncio.gather(*(one(u) for u in uuids))
        return {u: d for u, d in results if d is not None}

    def get_extra_data_type(self) -> ExtraDataType:
        return ExtraDataType.MEDIA

    async def from_creator(self, creator: MediaCreator) -> MediaExtraData:
        return MediaExtraData(
            media_uuids=list(creator.media_uuids),
            caption=creator.caption,
        )

    async def upload_data(
        self, entity: Optional[MediaExtraData], context: Optional[Dict[str, Any]] = None
    ) -> MediaExtraData:
        media_protocol = (context or {}).get("media_protocol")
        files = (context or {}).get("files") or []

        entity = entity or MediaExtraData()
        if not media_protocol or not files:
            return entity

        uuids = list(entity.media_uuids)
        for file in files:
            dto = await media_protocol.upload_media_and_add_ptr(
                content=await file.read(),
                filename=file.filename or "file",
                media_type=MediaType.ATTACHMENT,
                content_type=file.content_type,
            )
            if dto and dto.media:
                uuids.append(dto.media.uuid)

        return entity.model_copy(update={"media_uuids": uuids})

    async def unload_data(
        self, entity: MediaExtraData, context: Optional[Dict[str, Any]] = None
    ) -> None:
        media_protocol = (context or {}).get("media_protocol")
        if not media_protocol:
            return
        for media_uuid in entity.media_uuids:
            await media_protocol.remove_ptr(media_uuid)

    async def prepare_to_public(
            self, entity: MediaExtraData, viewer_uuid: Optional[str] = None
    ) -> Dict[str, Any]:
        data = entity.model_dump(mode="json")

        resolved = await self._fetch_many(entity.media_uuids)
        data["media"] = [resolved[u] for u in entity.media_uuids if u in resolved]
        return data

    async def prepare_to_private(self, entity: MediaExtraData) -> Dict[str, Any]:
        return entity.model_dump(mode="json")

    async def from_private(self, raw: Dict[str, Any]) -> MediaExtraData:
        return MediaExtraData.model_validate(raw)
