from src.general.repository.sql.sql_base_repository import BaseRepository
from typing import Optional

from src.general.repository.sql.sql_query import SqlQuery
from .chat_custom_mapper import ChatCustomMapper
from src.modules.chats.chat_custom.models.entities.chat_custom_entity import ChatCustomFields, ChatCustomEntity
from ...models.orm.chat_custom_orm import ChatCustomORM


class ChatCustomRepository(BaseRepository[ChatCustomFields, ChatCustomEntity, ChatCustomORM]):
    def __init__(self):
        mapper = ChatCustomMapper()
        super().__init__(
            mapper=mapper,
            model=ChatCustomORM,
            identifier_field=ChatCustomORM.uuid,
            immutable_fields=[ChatCustomORM.uuid, ChatCustomORM.chat_uuid],
        )

    async def get_chat_custom(self, chat_uuid: str) -> Optional[ChatCustomEntity]:
        return await self.get(SqlQuery[ChatCustomFields]().add_filter(ChatCustomFields.CHAT_UUID, chat_uuid))


def get_chat_custom_repository() -> ChatCustomRepository:
    return ChatCustomRepository()
