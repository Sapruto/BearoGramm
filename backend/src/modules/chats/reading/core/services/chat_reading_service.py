from datetime import datetime
from typing import List, Optional, Protocol, Sequence

from src.core.logger import get_logger
from src.general.repository.sql.sql_query import SqlQuery
from src.general.uow.uow_mixin import UowMixin

from src.modules.chats.reading.core.repositories.chat_reading_repository import (
    ChatReadingRepository,
    get_chat_reading_repository,
)
from src.modules.chats.reading.models.entities.chat_reading_entity import ChatReadingEntity, ChatReadingFields
from src.modules.messages.models.entities.message_entity import MessageEntity, MessageFields
from src.modules.messages.models.message_load_options import MessageLoadOptions

logger = get_logger(__name__)


class LastReadMessageUuidNotFound(Exception):
    pass


class MessageProtocol(Protocol):
    async def get_by_uuid(
        self,
        uuid: str,
        load_options: Optional[MessageLoadOptions] = None,
    ) -> Optional[MessageEntity]:
        pass

    async def count_messages_after(
        self,
        chat_uuid: str,
        after_created_at: Optional[datetime],
    ) -> int:
        pass

    async def get_all_with_options(
        self,
        query: SqlQuery[MessageFields],
        load_options: Optional[MessageLoadOptions] = None,
    ) -> Sequence[MessageEntity]:
        pass


class ChatReadingService:
    def __init__(
        self,
        message_service: MessageProtocol,
        chat_reading_repository: Optional[ChatReadingRepository] = None,
    ):
        self._message_service = message_service
        self._chat_reading_repository = chat_reading_repository or get_chat_reading_repository()

    async def get_reading(
        self, chat_uuid: str, user_uuid: str
    ) -> Optional[ChatReadingEntity]:
        query = (
            SqlQuery[ChatReadingFields]()
            .add_filter(ChatReadingFields.CHAT_UUID, chat_uuid)
            .add_filter(ChatReadingFields.USER_UUID, user_uuid)
        )
        return await self._chat_reading_repository.get(query)

    async def get_unread_count(self, chat_uuid: str, user_uuid: str) -> int:
        reading = await self.get_reading(chat_uuid, user_uuid)
        after_uuid = reading.last_read_message_uuid if reading else None

        after_message = (
            await self._message_service.get_by_uuid(after_uuid) if after_uuid else None
        )

        return await self._message_service.count_messages_after(
            chat_uuid=chat_uuid,
            after_created_at=after_message.created_at if after_message else None,
        )

    async def get_unread_counts(
        self, chat_uuids: List[str], user_uuid: str
    ) -> List[int]:
        counts: List[int] = []
        for chat_uuid in chat_uuids:
            counts.append(await self.get_unread_count(chat_uuid, user_uuid))
        return counts

    async def _get_last_message_uuid(self, chat_uuid: str) -> str:
        query = SqlQuery[MessageFields]()
        query.add_filter(MessageFields.CHAT_UUID, chat_uuid)
        query.add_order_by(MessageFields.CREATED_AT, "desc")
        query.limit = 1
        query.offset = 0

        messages = await self._message_service.get_all_with_options(query)
        if not messages:
            raise LastReadMessageUuidNotFound()
        return messages[0].uuid

    async def mark_read(
        self,
        chat_uuid: str,
        user_uuid: str,
        last_read_message_uuid: Optional[str],
    ) -> ChatReadingEntity:
        if not last_read_message_uuid:
            last_read_message_uuid = await self._get_last_message_uuid(chat_uuid)

        return await self._chat_reading_repository.upsert_last_read(
            chat_uuid=chat_uuid,
            user_uuid=user_uuid,
            last_read_message_uuid=last_read_message_uuid,
        )

    @property
    def uow_mixins(self) -> List[UowMixin]:
        return [self._chat_reading_repository]


def get_chat_reading_service(
    message_service: MessageProtocol,
) -> ChatReadingService:
    return ChatReadingService(message_service=message_service)
