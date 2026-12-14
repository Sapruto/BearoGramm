from src.general.repository.sql.sql_base_repository import BaseRepository
from src.general.repository.sql.sql_query import SqlQuery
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
            identifier_field=AuthORM.identifier,
            immutable_fields=(AuthORM.user_uuid, AuthORM.auth_type),
        )

    async def get_by_auth_type_and_identifier(
        self, auth_type: AuthType, identifier: str
    ) -> AuthEntity | None:
        return await self.get(
            SqlQuery(filters={
                AuthFields.AUTH_TYPE: auth_type,
                AuthFields.IDENTIFIER: identifier,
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
