from typing import Any, Optional

from src.general.repository.sql.sql_base_repository import BaseRepository
from src.general.repository.sql.sql_query import SqlQuery
from src.modules.user.core.infrastructure.repositories.user_repository import get_user_repository
from src.modules.user.core.models.entities.user_entity import UserEntity, UserFields
from ..models.entities.auth_entity import AuthEntity, AuthFields
from ..models.enums.auth_type import AuthType
from ..models.orm.auth_orm import AuthORM
from .auth_mapper import AuthMapper


class AuthRepository(BaseRepository[AuthFields, AuthEntity, AuthORM]):
    _default_orm_model = AuthORM

    def __init__(self) -> None:
        super().__init__(
            mapper=AuthMapper(),
            model=AuthORM,
            identifier_field=(AuthORM.auth_type, AuthORM.identifier),
            immutable_fields=(AuthORM.user_uuid, AuthORM.auth_type),
        )

    async def find_user_by_auth(self, auth_model: Any) -> Optional[UserEntity]:
        auth_entity = await self.get_by_auth_type_and_identifier(
            auth_model.auth_type,
            await self._mapper.to_orm_identifier(auth_model.get_identifier(), auth_model.auth_type),
        )
        if auth_entity is None:
            return None

        user_repository = get_user_repository()
        return await user_repository.get(
            SqlQuery(filters={UserFields.UUID: auth_entity.user_uuid})
        )

    async def get_by_auth_type_and_identifier(
        self, auth_type: AuthType, identifier: str
    ) -> Optional[AuthEntity]:
        return await self.get(
            SqlQuery(filters={
                AuthFields.AUTH_TYPE: auth_type,
                AuthFields.IDENTIFIER: await self._mapper.to_orm_identifier(identifier, auth_type),
            })
        )

    async def get_all_by_user(self, user_uuid: str) -> list[AuthEntity]:
        return await self.get_all(
            SqlQuery(filters={AuthFields.USER_UUID: user_uuid})
        )

    async def exists_for_user(
        self, user_uuid: str, auth_type: AuthType, identifier: str
    ) -> bool:
        return await self.count(
            SqlQuery(filters={
                AuthFields.USER_UUID: user_uuid,
                AuthFields.AUTH_TYPE: auth_type,
                AuthFields.IDENTIFIER: identifier,
            })
        ) > 0


def get_auth_repository() -> AuthRepository:
    return AuthRepository()
