from abc import ABC, abstractmethod
from typing import Any, Dict, Generic, TypeVar

from pydantic import BaseModel

from ...core.models.enums.auth_type import AuthType

Entity = TypeVar("Entity", bound=BaseModel)


class BaseAuthMapper(ABC, Generic[Entity]):
    auth_type: AuthType

    @abstractmethod
    def get_type(self) -> AuthType:
        pass

    @abstractmethod
    async def to_entity(self, orm: Dict[str, Any]) -> Entity:
        pass

    @abstractmethod
    async def to_orm(self, entity: Entity) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def to_entity_identifier(self, orm_identifier: Any) -> Any:
        pass

    @abstractmethod
    async def to_orm_identifier(self, entity_identifier: Any) -> Any:
        pass
