from typing import Optional

from src.general.repository.sql.sql_base_repository import BaseRepository

from .media_mapper import MediaMapper
from ...models.media_entity import MediaFields, MediaEntity
from ...models.media_orm import MediaORM


class MediaRepository(BaseRepository[MediaFields, MediaEntity, MediaORM]):
    def __init__(self):
        mapper = MediaMapper()
        super().__init__(
            mapper=mapper,
            model=MediaORM,
            identifier_field=MediaORM.uuid,
            immutable_fields=[MediaORM.uuid, MediaORM.created_at],
        )


def get_media_repository() -> MediaRepository:
    return MediaRepository()
