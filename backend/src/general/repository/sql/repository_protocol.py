from typing import Protocol, Optional, List, Any, Union, runtime_checkable
from src.general.repository.sql.sql_query import SqlQuery
from src.general.types_var import Entity as EntityType, Fields as FieldsType


@runtime_checkable
class UowProtocol(Protocol):
    @property
    def session(self) -> Any:  
        pass

    async def begin_uow(self, session: Any = None) -> None:  
        pass

    async def commit(self) -> bool:
        pass

    async def roll_back(self) -> None:  
        pass

    async def end_uow(self) -> None:  
        pass


class RepositoryProtocol(UowProtocol, Protocol[FieldsType, EntityType]):
    async def save(self, entity: EntityType) -> EntityType:  
        pass

    async def delete(self, query: SqlQuery[FieldsType]) -> int:  
        pass

    async def exists(self, value: Any, field: Optional[FieldsType] = None) -> bool:  
        pass

    async def get_by_field(
            self,
            value: Any,
            field: FieldsType,
            select_field: Optional[FieldsType] = None,
            for_update: bool = False,
    ) -> Optional[Union[EntityType, Any]]:  
        pass

    async def get(self, query: SqlQuery[FieldsType]) -> Optional[EntityType]:  
        pass

    async def get_all(self, query: SqlQuery[FieldsType]) -> List[EntityType]:  
        pass

    async def count(self, query: SqlQuery[FieldsType]) -> int:  
        pass
