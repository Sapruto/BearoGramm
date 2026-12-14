from typing import (Generic, Dict, Optional, Any, List, Tuple, Union, TypeVar, ClassVar, Sequence, Type, get_args,
                    get_origin)

from sqlalchemy import select, delete, func, and_, insert as sa_insert, desc, asc, Select, ColumnElement, inspect
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute
from contextlib import asynccontextmanager

from ..interfaces.base_repository_interface import BaseRepositoryInterface

from src.core.database import Base, AsyncSessionLocal
from src.core.logger import get_logger

from src.general.repository.sql.sql_base_mapper import BaseMapper
from src.general.repository.sql.sql_query import FilterOp, FilterValue, SqlQuery
from src.general.types_var import Entity as EntityType, OrmModel, Fields as FieldsType
from ...uow.uow_exceptions import UowBeginWithoutEnd
from ...uow.uow_mixin import UowMixin

from contextvars import ContextVar

logger = get_logger(__name__)

Mapper = TypeVar("Mapper", bound=BaseMapper)

_current_session: ContextVar[Optional[AsyncSession]] = ContextVar("current_session", default=None)


def get_insert(session: AsyncSession, model):
    dialect_name = session.get_bind().dialect.name

    if dialect_name == "postgresql":
        return pg_insert(model)
    if dialect_name == "sqlite":
        return sqlite_insert(model)

    return sa_insert(model)


class BaseRepository(
    Generic[FieldsType, EntityType, OrmModel],
    BaseRepositoryInterface[SqlQuery[FieldsType], FieldsType, EntityType],
    UowMixin,
):
    _default_orm_model: ClassVar[Optional[Type[Any]]] = None

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        for base in getattr(cls, "__orig_bases__", ()):
            origin = get_origin(base)
            if origin is not None and issubclass(origin, BaseRepository):
                args = get_args(base)
                if len(args) >= 3 and isinstance(args[2], type):
                    cls._default_orm_model = args[2]
                    break

    def __init__(
            self,
            mapper: Mapper,
            model: Optional[Type[OrmModel]] = None,
            identifier_field: Optional[Union[InstrumentedAttribute, Sequence[InstrumentedAttribute]]] = None,
            immutable_fields: Optional[Sequence[InstrumentedAttribute]] = None,
    ):
        orm_model = model or self._default_orm_model
        if orm_model is None:
            raise ValueError(
                f"{self.__class__.__name__}: specify OrmModel in Generic[...] or pass 'model' to __init__"
            )

        self._orm_model: Type[OrmModel] = orm_model
        self._mapper: Mapper = mapper

        self._token = None

        if identifier_field is None:
            pk_cols = list(inspect(self._orm_model).primary_key)
            if not pk_cols:
                raise ValueError(f"Model {self._orm_model.__name__} has no primary key")
            identifier_field = [getattr(self._orm_model, c.name) for c in pk_cols]

        if isinstance(identifier_field, (list, tuple)):
            self._identifier_fields: List[InstrumentedAttribute] = list(identifier_field)
        else:
            self._identifier_fields = [identifier_field]

        self._identifier_field: InstrumentedAttribute = self._identifier_fields[0]
        self._immutable_fields: List[InstrumentedAttribute] = (
                list(immutable_fields or []) + self._identifier_fields
        )

        self._session: Optional[AsyncSession] = None
        self._owns_session: bool = False

    @asynccontextmanager
    async def _use_session(self, auto_commit: bool = False):
        session = self._session or _current_session.get()
        if session is not None:
            yield session
            if auto_commit:
                await session.flush()
        else:
            async with AsyncSessionLocal() as new_session:
                yield new_session
                if auto_commit:
                    await new_session.commit()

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
        self, filters: Optional[Dict[FieldsType, FilterValue]]
    ) -> List[ColumnElement[bool]]:
        conditions: List[ColumnElement[bool]] = []
        for field, raw_val in (filters or {}).items():
            if isinstance(raw_val, tuple) and len(raw_val) == 2:
                op, val = raw_val
            else:
                op, val = FilterOp.EQ, raw_val

            op = FilterOp(op)

            if op == FilterOp.IS_NULL:
                orm_field = await self._to_orm_field(field)
                conditions.append(orm_field.is_(None) if val else orm_field.is_not(None))
                continue

            if op in (FilterOp.IN, FilterOp.NOT_IN):
                orm_field = await self._to_orm_field(field)
                converted = [
                    (await self._to_orm_value(field, item))[1] for item in val
                ]
                conditions.append(
                    orm_field.in_(converted)
                    if op == FilterOp.IN
                    else orm_field.not_in(converted)
                )
                continue

            orm_field, orm_value = await self._to_orm_value(field, val)

            if op == FilterOp.EQ:
                conditions.append(orm_field == orm_value)
            elif op == FilterOp.NE:
                conditions.append(orm_field != orm_value)
            elif op == FilterOp.GT:
                conditions.append(orm_field > orm_value)
            elif op == FilterOp.GTE:
                conditions.append(orm_field >= orm_value)
            elif op == FilterOp.LT:
                conditions.append(orm_field < orm_value)
            elif op == FilterOp.LTE:
                conditions.append(orm_field <= orm_value)
            elif op == FilterOp.LIKE:
                conditions.append(orm_field.like(orm_value))
            elif op == FilterOp.ILIKE:
                conditions.append(orm_field.ilike(orm_value))

        return conditions

    async def _apply_query(self, stmt: Select, query: SqlQuery[FieldsType]) -> Select:
        conditions = await self._build_where(query.filters)
        if conditions:
            stmt = stmt.where(and_(*conditions))

        for field, direction in (query.order_by or []):
            orm_field = await self._to_orm_field(field)
            stmt = stmt.order_by(
                desc(orm_field) if direction == "desc" else asc(orm_field)
            )

        if query.limit is not None:
            stmt = stmt.limit(query.limit)
        if query.offset is not None:
            stmt = stmt.offset(query.offset)

        return stmt

    async def save(self, entity: EntityType) -> EntityType:
        orm_obj = await self._to_orm(entity)

        identifier_names = {f.key for f in self._identifier_fields}

        immutable_names = {
            getattr(f, "key", getattr(f, "name", str(f)))
            for f in self._immutable_fields
        }
        immutable_names.update(identifier_names)

        data: Dict[str, Any] = {}
        for c in self._orm_model.__table__.columns:
            if not hasattr(orm_obj, c.name):
                continue
            val = getattr(orm_obj, c.name)
            if val is None and (
                    c.default is not None
                    or c.server_default is not None
                    or not c.nullable
            ):
                continue
            data[c.name] = val

        update_data = {
            k: v for k, v in data.items() if k not in immutable_names
        }
        for c in self._orm_model.__table__.columns:
            if c.name not in immutable_names and c.name not in update_data and c.onupdate is not None:
                arg = c.onupdate.arg
                update_data[c.name] = arg(None) if callable(arg) else arg

        async with self._use_session(auto_commit=True) as session:
            stmt = get_insert(session, self._orm_model).values(**data)

            if update_data:
                stmt = stmt.on_conflict_do_update(
                    index_elements=self._identifier_fields,
                    set_=update_data,
                )
            else:
                stmt = stmt.on_conflict_do_nothing(
                    index_elements=self._identifier_fields,
                )

            res = await session.execute(stmt.returning(self._orm_model))
            result = res.scalar_one_or_none()

            if result is None:
                cond = and_(*[
                    f == data.get(f.key) for f in self._identifier_fields
                ])
                res = await session.execute(
                    select(self._orm_model).where(cond)
                )
                result = res.scalar_one_or_none()

        if result is None:
            raise ValueError(f"Failed to save entity: {entity}")

        return await self._to_entity(result)

    async def delete(self, query: SqlQuery[FieldsType]) -> int:
        conditions = await self._build_where(query.filters)
        if not conditions:
            raise ValueError("Where condition is required for delete")

        stmt = delete(self._orm_model).where(and_(*conditions))

        async with self._use_session(auto_commit=True) as session:
            result = await session.execute(stmt)
            return result.rowcount

    async def exists(
        self, value: Any, field: Optional[FieldsType] = None
    ) -> bool:
        if field is None:
            orm_field = self._identifier_field
            orm_value = value
        else:
            orm_field = await self._to_orm_field(field)
            _, orm_value = await self._to_orm_value(field, value)

        stmt = select(orm_field).where(orm_field == orm_value).limit(1)

        async with self._use_session() as session:
            result = await session.execute(stmt)
            return result.scalar_one_or_none() is not None

    async def get_by_field(
        self,
        value: Any,
        field: FieldsType,
        select_field: Optional[FieldsType] = None,
        for_update: bool = False,
    ) -> Optional[Union[EntityType, Any]]:
        if field is None:
            raise ValueError("Field cannot be None in get_by_field")

        orm_field = await self._to_orm_field(field)
        _, orm_value = await self._to_orm_value(field, value)
        orm_select_field = (
            await self._to_orm_field(select_field) if select_field is not None else None
        )

        stmt = select(orm_select_field if orm_select_field is not None else self._orm_model).where(
            orm_field == orm_value
        )
        if for_update:
            stmt = stmt.with_for_update()

        async with self._use_session() as session:
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()

        if row is None:
            return None

        if select_field is not None:
            _, entity_value = await self._to_entity_value(orm_select_field, row)
            return entity_value

        return await self._to_entity(row)

    async def get(self, query: SqlQuery[FieldsType]) -> Optional[EntityType]:
        stmt = await self._apply_query(select(self._orm_model), query)
        stmt = stmt.limit(1)

        async with self._use_session() as session:
            result = await session.execute(stmt)
            orm = result.scalar_one_or_none()
            return await self._to_entity(orm) if orm is not None else None

    async def get_all(self, query: SqlQuery[FieldsType]) -> List[EntityType]:
        stmt = await self._apply_query(select(self._orm_model), query)

        async with self._use_session() as session:
            result = await session.execute(stmt)
            orms = result.scalars().all()

        return [await self._to_entity(r) for r in orms]

    async def count(self, query: SqlQuery[FieldsType]) -> int:
        stmt = select(func.count()).select_from(self._orm_model)
        conditions = await self._build_where(query.filters)
        if conditions:
            stmt = stmt.where(and_(*conditions))

        async with self._use_session() as session:
            result = await session.execute(stmt)
            return result.scalar_one()

    async def begin_uow(self, session: Optional[AsyncSession] = None) -> None:
        if self._session is not None:
            raise UowBeginWithoutEnd()
        shared = session or _current_session.get()
        self._owns_session = shared is None
        self._session = shared or AsyncSessionLocal()
        if self._owns_session:
            self._token = _current_session.set(self._session)

    async def commit(self) -> bool:
        if self._session is None:
            return False
        if self._owns_session:
            await self._session.commit()
        return True

    async def roll_back(self) -> None:
        if self._session is not None and self._owns_session and self._session.in_transaction():
            await self._session.rollback()

    async def end_uow(self) -> None:
        if self._session is None:
            return
        try:
            if self._owns_session:
                await self._session.close()
        finally:
            if self._token is not None:
                _current_session.reset(self._token)
                self._token = None
            self._session = None
            self._owns_session = False

    @property
    def session(self) -> Optional[AsyncSession]:
        return self._session

    @property
    def mapper(self) -> Mapper:
        return self._mapper


@asynccontextmanager
async def atomic(*repos: BaseRepository):
    if not repos:
        yield
        return

    first, *rest = repos
    await first.begin_uow()
    for repo in rest:
        await repo.begin_uow(session=first.session)
    try:
        yield
        await first.commit()
    except Exception:
        await first.roll_back()
        raise
    finally:
        for repo in reversed(repos):
            await repo.end_uow()
