from typing import Optional, List, Dict

from sqlalchemy import select

from src.core.database import AsyncSessionLocal
from src.general.repository.sql.sql_base_repository import BaseRepository
from src.general.repository.sql.sql_query import SqlQuery

from src.modules.chats.participants.core.repositories.participant_mapper import ParticipantMapper
from ...models.entities.participant_entity import ParticipantEntity, ParticipantFields
from ...models.enums import ResourceType
from ...models.orm.participant_orm import ParticipantORM


class ParticipantRepository(BaseRepository[ParticipantFields, ParticipantEntity, ParticipantORM]):
    def __init__(self):
        mapper = ParticipantMapper()
        super().__init__(
            mapper=mapper,
            model=ParticipantORM,
            identifier_field=ParticipantORM.uuid,
            immutable_fields=[ParticipantORM.uuid, ParticipantORM.created_at, ParticipantORM.user_uuid],
        )

    async def get_by_uuid(self, uuid: str) -> Optional[ParticipantEntity]:
        return await self.get(SqlQuery().add_filter(ParticipantFields.UUID, uuid))

    async def find_by_user(self, user_uuid: str) -> List[ParticipantEntity]:
        return await self.get_all(SqlQuery().add_filter(ParticipantFields.USER_UUID, user_uuid))

    async def find_by_resource(self, resource_uuid: str) -> List[ParticipantEntity]:
        return await self.get_all(SqlQuery().add_filter(ParticipantFields.RESOURCE_UUID, resource_uuid))

    async def find_by_resources(
            self,
            resource_uuids: List[str],
            resource_type: Optional[ResourceType] = None
    ) -> List[ParticipantEntity]:
        if not resource_uuids:
            return []

        stmt = select(ParticipantORM).where(
            ParticipantORM.resource_uuid.in_(resource_uuids)
        )
        if resource_type:
            stmt = stmt.where(ParticipantORM.resource_type == resource_type)

        async with AsyncSessionLocal() as session:
            result = await session.execute(stmt)
            orms = result.scalars().all()

        return [await self._to_entity(orm) for orm in orms]

    async def find_user_resource(
        self,
        user_uuid: str,
        resource_uuid: str,
        resource_type: ResourceType
    ) -> Optional[ParticipantEntity]:
        return await self.get(
            SqlQuery()
            .add_filter(field=ParticipantFields.USER_UUID, value=user_uuid)
            .add_filter(field=ParticipantFields.RESOURCE_UUID, value=resource_uuid)
            .add_filter(field=ParticipantFields.RESOURCE_TYPE, value=resource_type.value)
        )

    async def update_permissions(
        self,
        uuid: str,
        permissions: Dict[str, bool]
    ) -> Optional[ParticipantEntity]:
        result = await self.update(
            SqlQuery().add_filter(ParticipantFields.UUID, uuid),
            permissions=permissions
        )
        return result
