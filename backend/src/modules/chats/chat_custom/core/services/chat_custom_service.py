from typing import Optional

from src.general.repository.sql.sql_query import SqlQuery
from ..repository.chat_custom_repository import ChatCustomRepository, get_chat_custom_repository
from ...models.entities.chat_custom_entity import ChatCustomEntity, ChatCustomFields


class ChatCustomService:
    def __init__(self, chat_custom_repository: Optional[ChatCustomRepository] = None):
        self._chat_custom_repository = chat_custom_repository or get_chat_custom_repository()

    async def create_chat_custom(self, chat_uuid: str) -> bool:
        entity = ChatCustomEntity(chat_uuid=chat_uuid)
        return await self._chat_custom_repository.save(entity)

    async def update_chat_custom(self, name: Optional[str] = None, media_uuid: Optional[str] = None) -> bool:
        #TODO МНЕ НАСРАТЬ НА САМОМ ДЕЛЕ НА ЭТОТ МЕТОД
        pass

    async def get_chat_custom(self, chat_uuid: str) -> Optional[ChatCustomEntity]:
        return await self._chat_custom_repository.get(
            SqlQuery[ChatCustomFields]().add_filter(
                field=ChatCustomFields.CHAT_UUID,
                value=chat_uuid
            )
        )


def get_chat_custom_service() -> ChatCustomService:
    return ChatCustomService()
