from sqlalchemy import select

from src.core.database import AsyncSessionLocal
from src.general.repository.sql.sql_base_repository import BaseRepository
from typing import List

from .mappers.profile_custom_mapper import ProfileCustomMapper
from ...models.entities.profile_custom_entity import ProfileCustomFields, ProfileCustomEntity
from ...models.orm.profile_custom_orm import ProfileCustomORM


class ProfileCustomRepository(BaseRepository[ProfileCustomFields, ProfileCustomEntity, ProfileCustomORM]):
    def __init__(self):
        mapper = ProfileCustomMapper()
        super().__init__(
            mapper=mapper,
            model=ProfileCustomORM,
            identifier_field=ProfileCustomORM.uuid,
            immutable_fields=[ProfileCustomORM.uuid, ProfileCustomORM.user_uuid],
        )

    async def get_by_user_uuids(self, user_uuids: List[str]) -> List[ProfileCustomEntity]:
        if not user_uuids:
            return []
    
        stmt = select(ProfileCustomORM).where(
            ProfileCustomORM.user_uuid.in_(user_uuids)
        )
    
        async with AsyncSessionLocal() as session:
            result = await session.execute(stmt)
            orms = result.scalars().all()
    
        return [await self._to_entity(orm) for orm in orms]


def get_profile_custom_repository() -> ProfileCustomRepository:
    return ProfileCustomRepository()
