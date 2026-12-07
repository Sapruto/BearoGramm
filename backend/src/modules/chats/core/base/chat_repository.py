from typing import Optional, List, Tuple
from sqlalchemy import select, func, and_

from src.core.database import AsyncSessionLocal
from ..chat_types import ChatType
from src.modules.chats.core.models.orm.chat_orm import ChatORM
from src.modules.chats.core.models.entities.chat_entity import ChatEntity, ChatFields
from src.modules.chats.participants.models.enums import ResourceType
from src.modules.chats.participants import ParticipantORM
from src.general.repository.sql.sql_base_repository import BaseRepository

from src.modules.chats.core.base.chat_mapper import ChatMapper


class ChatRepository(BaseRepository[ChatFields, ChatEntity, ChatORM]):
    def __init__(self):
        mapper = ChatMapper()
        super().__init__(
            mapper=mapper,
            model=ChatORM,
            identifier_field=ChatORM.uuid,
            immutable_fields=[ChatORM.uuid, ChatORM.created_at, ChatORM.chat_type],
        )

    async def get_chat_by_participants(
            self,
            user_uuids: List[str],
            chat_type: ChatType = ChatType.DEFAULT,
    ) -> Optional[ChatEntity]:
        async with AsyncSessionLocal() as session:
            stmt = (
                select(ChatORM)
                .join(
                    ParticipantORM,
                    and_(
                        ParticipantORM.resource_uuid == ChatORM.uuid,
                        ParticipantORM.resource_type == ResourceType.CHAT
                    )
                )
                .where(
                    ChatORM.chat_type == chat_type,
                    ParticipantORM.user_uuid.in_(user_uuids)
                )
                .group_by(ChatORM.uuid)
                .having(func.count(ParticipantORM.user_uuid) == len(user_uuids))
            )

            result = await session.execute(stmt)
            chat_orm = result.scalar_one_or_none()

        if not chat_orm:
            return None

        return await self._to_entity(chat_orm)

    async def get_user_chats(
            self,
            user_uuid: str,
            limit: int = 50,
            offset: int = 0,
            show_new: bool = True,
            chat_type: ChatType = ChatType.DEFAULT,
    ) -> Tuple[List[ChatEntity], int]:
        async with AsyncSessionLocal() as session:
            user_chat_uuids = (
                select(ParticipantORM.resource_uuid)
                .where(
                    ParticipantORM.user_uuid == user_uuid,
                    ParticipantORM.resource_type == ResourceType.CHAT,
                )
                .scalar_subquery()
            )

            base_where = and_(
                ChatORM.chat_type == chat_type,
                ChatORM.uuid.in_(user_chat_uuids),
            )

            total: int = (
                await session.execute(
                    select(func.count()).select_from(ChatORM).where(base_where)
                )
            ).scalar_one()

            if total == 0:
                return [], 0

            activity = func.coalesce(ChatORM.last_message_at, ChatORM.created_at)

            order_by_clause = (
                activity.desc() if show_new else activity.asc()
            )

            stmt = (
                select(ChatORM)
                .where(base_where)
                .order_by(order_by_clause, ChatORM.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
            chats_orm = (await session.execute(stmt)).scalars().all()

            chats: List[ChatEntity] = [await self._to_entity(c) for c in chats_orm]

        return chats, total

    async def exists_by_chat_uuid(self, chat_uuid: str) -> bool:
        return await self.exists(chat_uuid, ChatFields.UUID)


def get_chat_repository() -> ChatRepository:
    return ChatRepository()
