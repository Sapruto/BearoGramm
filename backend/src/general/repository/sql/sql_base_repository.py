from typing import Generic, Dict, Optional, Any, List, Tuple, Union, TypeVar
from sqlalchemy.orm import InstrumentedAttribute

from ..interfaces.base_repository_interface import BaseRepositoryInterface

from src.general.db.base_manager import OnConflictAction, ObjectAlreadyExistsError
from src.core.database import Base
from src.core.logger import get_logger

from src.general.repository.sql.sql_base_mapper import BaseMapper
from src.general.repository.exception import NotConvertableError
from src.general.repository.sql.sql_query import SqlQuery
from src.general.types_var import Entity as EntityType, Fields as FieldsType, Manager
from ...uow.uow_mixin import UowMixin

logger = get_logger(__name__)

Mapper = TypeVar("Mapper", bound=BaseMapper)

#TODO add logic with uow mixin
class BaseRepository(
    Generic[Manager, FieldsType, EntityType],
    BaseRepositoryInterface[SqlQuery[FieldsType], FieldsType, EntityType],
):
    def __init__(self, manager: Manager, mapper: Mapper):
        self.manager = manager
        self.orm_model = manager.model

        self._mapper = mapper

    async def _to_orm(self, entity_type: EntityType) -> Base:
        return await self._mapper.to_orm(entity_type)

    async def _to_entity(self, orm: Any) -> EntityType:
        return await self._mapper.to_entity(orm)

    async def _to_orm_value(
        self, field: FieldsType, value: Any
    ) -> Tuple[InstrumentedAttribute, Any]:
        return await self._mapper.to_orm_value(field, value)

    async def _to_entity_value(
        self, field: InstrumentedAttribute, value: Any
    ) -> Tuple[FieldsType, Any]:
        return await self._mapper.to_entity_value(field, value)

    async def _to_orm_field(self, field: FieldsType) -> InstrumentedAttribute:
        return await self._mapper.to_orm_field(field)

    async def _to_entity_field(self, field: InstrumentedAttribute) -> FieldsType:
        return await self._mapper.to_entity_field(field)

    async def _build_where(
        self, filters: Dict[FieldsType, Any]
    ) -> Dict[InstrumentedAttribute, Any]:
        result = {}
        for field, value in (filters or {}).items():
            try:
                orm_field, orm_value = await self._to_orm_value(field, value)
                result[orm_field] = orm_value
            except NotConvertableError as e:
                logger.error(f"Skipping filter {field}={value}: {e}")
                raise
        return result

    async def _update_from_orm(self, orm_obj: Base) -> Optional[Base]:
        identifier_field = self.manager.identifier_field
        identifier_name = identifier_field.key
        identifier_value = getattr(orm_obj, identifier_name, None)

        if identifier_value is None:
            raise ValueError(
                f"Cannot update: identifier field '{identifier_name}' is None"
            )

        immutable_names = {
            getattr(f, "key", getattr(f, "name", str(f)))
            for f in self.manager.immutable_fields
        }
        immutable_names.add(identifier_name)

        data = {
            c.name: getattr(orm_obj, c.name)
            for c in self.manager.model.__table__.columns
            if c.name not in immutable_names and hasattr(orm_obj, c.name)
        }

        if not data:
            return await self.manager.get_by_field(
                identifier_value, identifier_field
            )

        return await self.manager.update(
            where={identifier_field: identifier_value},
            **data,
        )

    async def save(self, entity: EntityType, to_update: bool = False) -> EntityType:
        try:
            orm_obj = await self._to_orm(entity)

            if not to_update:
                result = await self.manager.create(
                    orm_obj, on_conflict=OnConflictAction.NOTHING
                )
            else:
                result = await self._update_from_orm(orm_obj)
                if result is None:
                    result = await self.manager.create(
                        orm_obj, on_conflict=OnConflictAction.NOTHING
                    )

            if result is None:
                raise ValueError(f"Failed to save entity: {entity}")

            return await self._to_entity(result)
        except ObjectAlreadyExistsError:
            logger.warning(f"Object already exists: {entity}")
            raise
        except Exception as e:
            logger.error(f"Error saving entity: {e}")
            raise

    async def delete(self, query: SqlQuery[FieldsType]) -> int:
        try:
            where = await self._build_where(query.filters or {})
            return await self.manager.delete(where=where)
        except NotConvertableError as e:
            logger.error(f"Conversion error in delete: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in delete: {e}")
            raise

    async def get_by_field(
            self, value: Any, field: FieldsType, select_field: Optional[FieldsType] = None
    ) -> Optional[Union[EntityType, Any]]:
        try:
            if field is None:
                logger.error("Field cannot be None in get_by_field")
                return None

            orm_field = await self._to_orm_field(field)
            _, orm_value = await self._to_orm_value(field, value)
            orm_select_field = (
                await self._to_orm_field(select_field) if select_field else None
            )

            result = await self.manager.get_by_field(
                orm_value, orm_field, orm_select_field
            )

            if result is None:
                return None

            if select_field is not None:
                _, entity_value = await self._to_entity_value(orm_select_field, result)
                return entity_value

            return await self._to_entity(result)

        except NotConvertableError as e:
            logger.error(f"Conversion error in get_by_field: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in get_by_field: {e}", exc_info=True)
            raise

    async def get(self, query: SqlQuery[FieldsType]) -> Optional[EntityType]:
        try:
            where = await self._build_where(query.filters or {})
            results = await self.manager.get_all(where=where, limit=1)
            return await self._to_entity(results[0]) if results else None
        except NotConvertableError as e:
            logger.error(f"Conversion error in get: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in get: {e}")
            raise

    async def get_all(self, query: SqlQuery[FieldsType]) -> List[EntityType]:
        try:
            where = await self._build_where(query.filters or {})

            orm_order_by = []
            for field, direction in (query.order_by or []):
                orm_field = await self._to_orm_field(field)
                orm_order_by.append((orm_field, direction))

            results = await self.manager.get_all(
                where=where,
                limit=query.limit,
                offset=query.offset,
                order_by=orm_order_by or None,
            )
            return [await self._to_entity(r) for r in results]
        except NotConvertableError as e:
            logger.error(f"Conversion error in get_all: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in get_all: {e}")
            raise

    async def count(self, query: SqlQuery[FieldsType]) -> int:
        try:
            where = await self._build_where(query.filters or {})
            return await self.manager.count(where=where)
        except NotConvertableError as e:
            logger.error(f"Conversion error in count: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in count: {e}")
            raise
