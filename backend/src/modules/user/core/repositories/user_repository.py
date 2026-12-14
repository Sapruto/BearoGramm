from src.general.repository.sql.sql_base_repository import BaseRepository

from .mappers.user_mapper import UserMapper
from src.modules.user.core.models import UserFields, UserEntity
from src.modules.user.core.models import UserORM


class UserRepository(BaseRepository[UserFields, UserEntity, UserORM]):
    def __init__(self):
        mapper = UserMapper()
        super().__init__(
            mapper=mapper,
            model=UserORM,
            identifier_field=UserORM.uuid,
            immutable_fields=[UserORM.uuid, UserORM.created_at],
        )


def get_user_repository() -> UserRepository:
    return UserRepository()
