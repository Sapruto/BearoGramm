from typing import Optional, Protocol

from src.general.repository.sql.sql_query import SqlQuery
from ..models.dto.chat_custom_requests import UpdateChatCustomRequest
from ..models.dto.chat_custom_responses import UpdateChatCustomResponse
from ..models.entities.chat_custom_entity import ChatCustomEntity, ChatCustomFields

from src.general.repository.sql.repository_protocol import RepositoryProtocol


class ChatProtocol(Protocol):
    pass


class ChatCustomUseCase:
    def __init__(self, chat_custom_protocol: RepositoryProtocol, chat_protocol: ChatProtocol):
        self._chat_custom_protocol = chat_custom_protocol
        self._chat_protocol = chat_protocol
        #TODO Add media_protocl, get dto and router

    async def update_chat_custom(self, request: UpdateChatCustomRequest) -> UpdateChatCustomResponse:
        pass

    async def get_chat_custom(self, chat_uuid: str) -> Optional[ChatCustomEntity]:
        return await self._chat_custom_protocol.get(SqlQuery().add_filter(ChatCustomFields.UUID, chat_uuid))
