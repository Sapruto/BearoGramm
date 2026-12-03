import asyncio
import threading
from typing import Any, ClassVar, Mapping, Optional, Sequence, Union

from pydantic import SerializationInfo, model_serializer

from src.core.logger import get_logger
from ..exceptions import NotFoundError
from .media_service import get_media_service
from ...models.dto import MediaDTO

logger = get_logger(__name__)

_loop = asyncio.new_event_loop()
threading.Thread(target=_loop.run_forever, daemon=True, name="media-resolver").start()


async def _fetch_many(uuids: list[str]) -> dict[str, MediaDTO]:
    service = get_media_service()

    async def one(u: str) -> Optional[MediaDTO]:
        try:
            return await service.get_media(u)
        except NotFoundError:
            logger.warning(f"Media not found: {u}")
        except Exception as e:
            logger.error(f"Media resolve failed uuid={u}: {e}")
        return None

    res = await asyncio.gather(*(one(u) for u in uuids))
    return {u: d for u, d in zip(uuids, res) if d}


def _resolve_sync(uuids: list[str]) -> dict[str, MediaDTO]:
    if not uuids:
        return {}
    return asyncio.run_coroutine_threadsafe(_fetch_many(uuids), _loop).result(timeout=10)


def _default_target(name: str) -> str:
    if name.endswith("_uuids"):
        return name[:-6] + "s"
    if name.endswith("_uuid"):
        return name[:-5]
    return name + "_media"


class MediaModel:
    media_map: ClassVar[dict[str, str]] = {}
    media_keep_uuids: ClassVar[bool] = True

    def __init_subclass__(
        cls,
        media: Union[Mapping[str, str], Sequence[str]] = (),
        keep_uuids: Optional[bool] = None,
        **kwargs: Any,
    ) -> None:
        super().__init_subclass__(**kwargs)
        if not isinstance(media, Mapping):
            media = {f: _default_target(f) for f in media}
        cls.media_map = {**cls.media_map, **media}
        if keep_uuids is not None:
            cls.media_keep_uuids = keep_uuids

    @model_serializer(mode="wrap")
    def _serialize_media(self, handler, info: SerializationInfo):
        data = handler(self)
        if info.mode != "json" or not isinstance(data, dict) or not self.media_map:
            return data

        values = {src: getattr(self, src, None) for src in self.media_map}
        uuids: list[str] = []
        for v in values.values():
            if isinstance(v, str):
                uuids.append(v)
            elif isinstance(v, (list, tuple, set)):
                uuids.extend(x for x in v if isinstance(x, str))

        media = _resolve_sync(list(dict.fromkeys(uuids)))

        for src, dst in self.media_map.items():
            v = values[src]
            if not self.media_keep_uuids:
                data.pop(src, None)
            if isinstance(v, str):
                dto = media.get(v)
                data[dst] = dto.model_dump(mode="json") if dto else None
            elif isinstance(v, (list, tuple, set)):
                data[dst] = [media[x].model_dump(mode="json") for x in v if x in media]
            else:
                data[dst] = None
        return data
