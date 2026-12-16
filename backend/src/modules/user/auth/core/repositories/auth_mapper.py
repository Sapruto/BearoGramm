from typing import Any, Dict, Optional, Tuple, Union

from sqlalchemy.orm import InstrumentedAttribute

from src.general.repository.sql.sql_base_mapper import BaseMapper
from src.modules.user.auth.core.models.entities.auth_entity import AuthFields, AuthEntity
from src.modules.user.auth.core.models.enums.auth_type import AuthType
from src.modules.user.auth.core.models.orm.auth_orm import AuthORM
from src.modules.user.auth.core.registry.factory import get_global_registry

_FIELDS_REQUIRING_AUTH_TYPE = {AuthFields.IDENTIFIER, AuthFields.AUTH_PAYLOAD}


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

    @staticmethod
    def _coerce_auth_type(auth_type: Union[AuthType, str]) -> AuthType:
        return auth_type if isinstance(auth_type, AuthType) else AuthType(auth_type)

    def _sub_mapper(self, auth_type: Union[AuthType, str]):
        return self._registry.get_mapper(self._coerce_auth_type(auth_type))

    @staticmethod
    def _require_auth_type(
        field: AuthFields, auth_type: Optional[Union[AuthType, str]]
    ) -> Union[AuthType, str]:
        if auth_type is None:
            raise ValueError(f"auth_type is required to map field {field!r}")
        return auth_type

    async def to_orm(self, entity: AuthEntity) -> AuthORM:
        mapper = self._sub_mapper(entity.auth_type)
        return AuthORM(
            user_uuid=entity.user_uuid,
            auth_type=self._coerce_auth_type(entity.auth_type),
            identifier=await mapper.to_orm_identifier(entity.identifier),
            auth_payload=await mapper.to_orm(entity.auth_payload),
        )

    async def to_entity(self, orm: AuthORM) -> AuthEntity:
        mapper = self._sub_mapper(orm.auth_type)
        return AuthEntity(
            user_uuid=orm.user_uuid,
            auth_type=self._coerce_auth_type(orm.auth_type),
            identifier=await mapper.to_entity_identifier(orm.identifier),
            auth_payload=await mapper.to_entity(orm.auth_payload),
        )

    async def to_orm_value(
            self,
            field: AuthFields,
            value: Any,
            auth_type: Optional[Union[AuthType, str]] = None,
    ) -> Tuple[InstrumentedAttribute, Any]:
        orm_field = await self.to_orm_field(field)

        if field == AuthFields.AUTH_TYPE:
            return orm_field, self._coerce_auth_type(value)

        if field == AuthFields.IDENTIFIER:
            if auth_type is None:
                return orm_field, value
            mapper = self._sub_mapper(auth_type)
            return orm_field, await mapper.to_orm_identifier(value)

        if field == AuthFields.AUTH_PAYLOAD:
            mapper = self._sub_mapper(self._require_auth_type(field, auth_type))
            return orm_field, await mapper.to_orm(value)

        return orm_field, value

    async def to_entity_value(
        self,
        field: InstrumentedAttribute,
        value: Any,
        auth_type: Optional[Union[AuthType, str]] = None,
    ) -> Tuple[AuthFields, Any]:
        entity_field = await self.to_entity_field(field)

        if entity_field == AuthFields.AUTH_TYPE:
            return entity_field, self._coerce_auth_type(value)

        if entity_field in _FIELDS_REQUIRING_AUTH_TYPE:
            mapper = self._sub_mapper(self._require_auth_type(entity_field, auth_type))
            if entity_field == AuthFields.IDENTIFIER:
                return entity_field, await mapper.to_entity_identifier(value)
            return entity_field, await mapper.to_entity(value)

        return entity_field, value

    async def to_orm_value_with_auth_type(
        self, field: AuthFields, value: Any, auth_type: Union[AuthType, str]
    ) -> Tuple[InstrumentedAttribute, Any]:
        return await self.to_orm_value(field, value, auth_type)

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
        self, identifier: Any, auth_type: Union[AuthType, str]
    ) -> str:
        return await self._sub_mapper(auth_type).to_orm_identifier(identifier)

    async def to_entity_identifier(
        self, identifier: Any, auth_type: Union[AuthType, str]
    ) -> Any:
        return await self._sub_mapper(auth_type).to_entity_identifier(identifier)
