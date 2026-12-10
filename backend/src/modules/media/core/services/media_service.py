import hashlib
import mimetypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

from src.core.logger import get_logger
from src.core.paths import STATIC_ROOT
from src.core.settings import Settings
from src.general.repository.sql.sql_query import SqlQuery
from src.general.uow.uow_mixin import UowMixin
from ..exceptions import NotFoundError, InvalidMedia, StorageUploadException, RepositorySaveException
from ..repositories.media_repository import (
    MediaRepository,
    get_media_repository,
)
from ..storages.storage_api import StorageAPI, get_storage_api
from ..validators.media_validator import MediaValidator, get_default_media_validator
from ...models.dto import (
    MediaDTO,
    UploadMediaResponse,
    MediaExistsResponse,
)
from ...models.enums import MediaType
from ...models.media_entity import MediaEntity, MediaFields

logger = get_logger(__name__)


class MediaService(UowMixin):
    def __init__(
            self,
            storage: Optional[StorageAPI] = None,
            validator: Optional[MediaValidator] = None,
            repository: Optional[MediaRepository] = None,
    ):
        self._storage = storage or get_storage_api()
        self._validator = validator or get_default_media_validator()
        self._repository = repository or get_media_repository()

        self._in_uow = False
        self._uploaded_keys: set[str] = set()
        self._keys_to_delete: set[str] = set()

    async def _unload_quietly(self, keys: set[str]) -> None:
        for key in keys:
            try:
                await self._storage.unload_file(key)
            except Exception as e:
                logger.error(f"Storage unload failed key={key}: {e}")

    async def _delete_from_storage(self, key: str) -> None:
        if self._in_uow:
            self._keys_to_delete.add(key)
        else:
            await self._storage.unload_file(key)

    def _track_upload(self, key: str) -> None:
        if not self._in_uow:
            return
        if key in self._keys_to_delete:
            self._keys_to_delete.discard(key)
        else:
            self._uploaded_keys.add(key)

    @staticmethod
    def _make_media_uuid() -> str:
        return str(uuid4())

    @staticmethod
    def _storage_key_from_url(url: str) -> str:
        return url.rsplit("/", 1)[-1]

    @staticmethod
    def _compute_hash(content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()

    @staticmethod
    def _make_full_url(url: str):
        return Settings.MEDIA_BASE_URL + "/" + url

    @staticmethod
    def _to_dto(entity: MediaEntity) -> MediaDTO:
        return MediaDTO(
            uuid=entity.uuid,
            filename=entity.filename,
            url=entity.full_url,
            content_type=entity.content_type,
            size=entity.size,
            uploaded_at=entity.created_at,
            castrated_url=entity.url,
        )

    async def _validate_file_or_delete(self, entity: MediaEntity) -> bool:
        if entity.is_server_file:
            return True

        if entity.ptrs < 0 or (entity.updated_at is not None and entity.ptrs == 0):
            await self._repository.delete(
                SqlQuery[MediaFields]().add_filter(field=MediaFields.UUID, value=entity.uuid)
            )
            await self._delete_from_storage(self._storage_key_from_url(entity.url))
            return False
        return True

    async def _get_or_raise(self, media_uuid: str) -> MediaEntity:
        entity = await self._repository.get(
            SqlQuery[MediaFields]().add_filter(field=MediaFields.UUID, value=media_uuid)
        )

        if not entity:
            raise NotFoundError(f"Media not found: {media_uuid}")

        if not await self._validate_file_or_delete(entity):
            raise NotFoundError(f"Media deleted because ptrs is zero: {media_uuid}")

        return entity

    async def upload_media(
            self,
            content: bytes,
            filename: str,
            media_type: MediaType,
            content_type: str,
            is_server_file: bool = False,
    ) -> UploadMediaResponse:
        is_valid, content, real_content_type, err = self._validator.validate_file_with_xss(
            content, content_type
        )
        if not is_valid:
            logger.warning(f"Media validation failed: {err}")
            raise InvalidMedia()

        is_valid, err = self._validator.validate_other(content, content_type, media_type)
        if not is_valid:
            logger.warning(f"Media validation failed: {err}")
            raise InvalidMedia()

        media_hash = self._compute_hash(content)

        existing = await self._repository.get(
            SqlQuery[MediaFields]().add_filter(MediaFields.HASH, media_hash)
        )
        if existing:
            return UploadMediaResponse(success=True, media=self._to_dto(existing), exists=True)

        ok, url = await self._storage.upload_file(
            file_content=content,
            filename=filename,
            content_type=content_type,
        )
        if not ok or not url:
            logger.error(f"Media upload failed: {url}")
            raise StorageUploadException()

        key = self._storage_key_from_url(url)
        self._track_upload(key)

        entity = MediaEntity(
            uuid=self._make_media_uuid(),
            full_url=self._make_full_url(url),
            url=url,
            hash=media_hash,
            filename=filename,
            content_type=content_type or "application/octet-stream",
            media_type=media_type,
            size=len(content),
            version=1,
            ptrs=1,
            created_at=datetime.now(timezone.utc),
            is_server_file=is_server_file,
        )

        try:
            saved = await self._repository.save(entity)
        except Exception as e:
            logger.error(f"Failed to persist media: {e}")
            if self._in_uow:
                raise
            await self._unload_quietly({key})
            raise RepositorySaveException()

        return UploadMediaResponse(success=True, media=self._to_dto(saved))

    async def upload_media_and_add_ptr(
            self,
            content: bytes,
            filename: str,
            media_type: MediaType,
            content_type: str,
            is_server_file: bool = False,
    ) -> UploadMediaResponse:
        result = await self.upload_media(content, filename, media_type, content_type, is_server_file)
        if result.exists:
            await self.add_ptr(result.media.uuid)
        return result

    async def get_or_create_server_file(
            self,
            storage_path: Path,
            file_name: str,
    ) -> Optional[str]:
        storage_path_str = storage_path.as_posix()
        full_url = self._make_full_url(storage_path_str)

        full_path = STATIC_ROOT / storage_path
        if not full_path.is_file():
            logger.warning(f"Server file not found: {full_path}")
            return None

        content = full_path.read_bytes()
        media_hash = self._compute_hash(content)

        entity = await self._repository.get(
            SqlQuery[MediaFields]().add_filter(field=MediaFields.HASH, value=media_hash)
        )
        if entity:
            return entity.uuid

        media_uuid = self._make_media_uuid()
        entity = MediaEntity(
            uuid=media_uuid,
            full_url=full_url,
            url=storage_path_str,
            hash=media_hash,
            filename=file_name,
            content_type=mimetypes.guess_type(file_name)[0] or "application/octet-stream",
            media_type=MediaType.IMAGE,
            size=len(content),
            version=1,
            ptrs=1,
            created_at=datetime.now(timezone.utc),
            is_server_file=True,
        )

        try:
            saved = await self._repository.save(entity)
            if saved is not None:
                logger.info(f"media created uuid={saved.uuid} url={saved.url}")
            else:
                logger.info(f"media already exists uuid={media_uuid}")
        except Exception as e:
            if self._in_uow:
                raise
            logger.warning(f"media save skipped uuid={media_uuid}: {e}")

        return media_uuid

    async def add_ptr(self, media_uuid: str) -> bool:
        entity = await self._get_or_raise(media_uuid)
        entity.ptrs += 1
        await self._repository.save(entity)
        return True

    async def remove_ptr(self, media_uuid: str) -> bool:
        entity = await self._get_or_raise(media_uuid)
        entity.ptrs -= 1
        if await self._validate_file_or_delete(entity):
            await self._repository.save(entity)
        return True

    async def media_exists(self, media_uuid: str) -> MediaExistsResponse:
        entity = await self._get_or_raise(media_uuid)
        storage_key = self._storage_key_from_url(entity.url)
        exists = await self._storage.storage_impl.file_exists(storage_key)
        return MediaExistsResponse(exists=exists, filename=entity.filename)

    async def get_media(self, media_uuid: str) -> MediaDTO:
        entity = await self._get_or_raise(media_uuid)
        return self._to_dto(entity)

    async def get_media_by_url(self, url: str) -> Optional[MediaDTO]:
        entity = await self._repository.get(SqlQuery[MediaFields](field=MediaFields.URL, value=url))

        if not entity:
            return None

        if entity.ptrs == 0:
            await self._repository.delete(
                SqlQuery[MediaFields]().add_filter(field=MediaFields.URL, value=entity.url)
            )
            return None

        return self._to_dto(entity)

    async def verify_avatar_url(self, avatar_url: str) -> bool:
        return await self.verify_avatar_url_and_get(avatar_url) is not None

    async def verify_avatar_url_and_get(self, avatar_url: str) -> Optional[MediaDTO]:
        media = await self._repository.get(
            SqlQuery[MediaFields](value=avatar_url, field=MediaFields.URL)
        )
        if not media or media.media_type != MediaType.IMAGE:
            return None
        return self._to_dto(media)

    async def begin_uow(self) -> None:
        if self._in_uow:
            raise RuntimeError("UoW already started")
        await self._repository.begin_uow()
        self._in_uow = True
        self._uploaded_keys.clear()
        self._keys_to_delete.clear()

    async def commit(self) -> bool:
        if not self._in_uow:
            raise RuntimeError("UoW is not started")
        try:
            committed = await self._repository.commit()
        except Exception:
            await self.roll_back()
            raise

        if not committed:
            await self.roll_back()
            return False

        keys_to_delete = set(self._keys_to_delete)
        self._uploaded_keys.clear()
        self._keys_to_delete.clear()
        await self._unload_quietly(keys_to_delete)
        return True

    async def roll_back(self) -> None:
        if not self._in_uow:
            return
        uploaded = set(self._uploaded_keys)
        self._uploaded_keys.clear()
        self._keys_to_delete.clear()
        try:
            await self._repository.roll_back()
        finally:
            await self._unload_quietly(uploaded)

    async def end_uow(self) -> None:
        if not self._in_uow:
            return
        try:
            if self._uploaded_keys or self._keys_to_delete:
                await self.roll_back()
        finally:
            self._in_uow = False
            await self._repository.end_uow()


def get_media_service() -> MediaService:
    return MediaService()
