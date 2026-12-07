from src.general.repository.sql.sql_base_repository import BaseRepository

from .mappers.friend_mapper import FriendMapper
from ...models.entities.friend_entity import FriendFields, FriendEntity
from ...models.orm.friend_orm import FriendORM


class FriendRepository(BaseRepository[FriendFields, FriendEntity, FriendORM]):
    def __init__(self):
        mapper = FriendMapper()
        super().__init__(
            mapper=mapper,
            model=FriendORM,
            identifier_field=FriendORM.uuid,
            immutable_fields=[
                FriendORM.uuid,
                FriendORM.created_at,
            ],
        )


def get_friend_repository() -> FriendRepository:
    return FriendRepository()
