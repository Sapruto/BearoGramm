from typing import Any, Dict, Tuple

from sqlalchemy.orm import InstrumentedAttribute

from src.general.repository.sql.sql_base_mapper import BaseMapper
from ..registry.factory import get_global_registry
from ..models.entities.auth_entity import AuthEntity, AuthFields
from ..models.enums.auth_type import AuthType
from ..models.orm.auth_orm import AuthORM


class AuthMapper(BaseMapper[AuthEntity, AuthORM, AuthFields]):
    field_mapping: Dict[AuthFields, InstrumentedAttribute] = {
        AuthFields.USER_UUID: AuthORM.user_uuid,
        AuthFields.AUTH_TYPE: AuthORM.auth_type,
        AuthFields.IDENTIFIER: AuthORM.identifier,
        AuthFields.AUTH_PAYLOAD: AuthORM.auth_payload,
    }

    def __init__(self) -> None:
        super().__init__()
        self._registry = get_global_registry()

    async def to_orm(self, entity: AuthEntity) -> AuthORM:
        mapper = self._registry.get_mapper(entity.auth_type)
        payload = await mapper.to_orm(entity.auth_payload)
        identifier = await mapper.to_orm_identifier(entity.identifier)
        return AuthORM(
            user_uuid=entity.user_uuid,
            auth_type=entity.auth_type,
            identifier=identifier,
            auth_payload=payload,
        )

    async def to_entity(self, orm: AuthORM) -> AuthEntity:
        mapper = self._registry.get_mapper(orm.auth_type)
        auth_model = await mapper.to_entity(orm.auth_payload)
        identifier = await mapper.to_entity_identifier(orm.identifier)
        return AuthEntity(
            user_uuid=orm.user_uuid,
            auth_type=orm.auth_type,
            identifier=identifier,
            auth_payload=auth_model,
        )

    async def to_orm_value(
        self, field: AuthFields, value: Any
    ) -> Tuple[InstrumentedAttribute, Any]:
        orm_field = self.field_mapping[field]

        if field == AuthFields.IDENTIFIER:
            return await self._registry.get_mapper(value.auth_type).to_orm_identifier(value)

        if field == AuthFields.AUTH_TYPE:
            return orm_field, AuthType(value)
        if field == AuthFields.AUTH_PAYLOAD:
            mapper = self._registry.get_mapper(value.auth_type)
            return orm_field, await mapper.to_orm(value)
        return orm_field, value

    async def to_entity_value(
        self, field: InstrumentedAttribute, value: Any
    ) -> Tuple[AuthFields, Any]:
        entity_field = self.reverse_field_mapping[field]
        if entity_field == AuthFields.AUTH_TYPE:
            return entity_field, AuthType(value)
        return entity_field, value

    async def to_orm_field(self, field: AuthFields) -> InstrumentedAttribute:
        try:
            return self.field_mapping[field]
        except KeyError:
            raise KeyError(f"Unknown AuthFields: {field!r}") from None

    async def to_entity_field(self, field: InstrumentedAttribute) -> AuthFields:
        try:
            return self.reverse_field_mapping[field]
        except KeyError:
            raise KeyError(f"Unknown ORM field: {field!r}") from None

    async def to_orm_identifier(
        self, identifier: Any, auth_type: AuthType
    ) -> str:
        auth_type = auth_type if isinstance(auth_type, AuthType) else AuthType(auth_type)
        mapper = self._registry.get_mapper(auth_type)
        return await mapper.to_orm_identifier(identifier)

    async def to_entity_identifier(
        self, identifier: Any, auth_type: AuthType
    ) -> Any:
        auth_type = auth_type if isinstance(auth_type, AuthType) else AuthType(auth_type)
        mapper = self._registry.get_mapper(auth_type)
        return await mapper.to_entity_identifier(identifier)
