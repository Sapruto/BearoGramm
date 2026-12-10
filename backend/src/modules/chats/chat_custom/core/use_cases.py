from typing import Optional, Protocol

from src.general.repository.sql.sql_query import SqlQuery
from .exceptions import HasNotAccessToAction
from ..models.dto.chat_custom_requests import UpdateChatCustomRequest
from ..models.dto.chat_custom_responses import UpdateChatCustomResponse
from ..models.entities.chat_custom_entity import ChatCustomEntity, ChatCustomFields

from src.general.repository.sql.repository_protocol import RepositoryProtocol
from ...participants.models.enums import ActionTypification, ResourceType


class PermissionProtocol(Protocol):
    async def validate(
        self,
        user_uuid: str,
        resource_uuid: str,
        resource_type: ResourceType,
        action: Optional[ActionTypification] = None,
    ) -> bool:
        pass


class ChatCustomUseCase:
    def __init__(self, chat_custom_protocol: RepositoryProtocol, permission_protocol: PermissionProtocol):
        self._chat_custom_protocol = chat_custom_protocol
        self._permission_protocol = permission_protocol
        #TODO Add media_protocl, get dto and router

    async def update_chat_custom(self, user_uuid: str,  request: UpdateChatCustomRequest) -> UpdateChatCustomResponse:
        if not await self._permission_protocol.validate(
            user_uuid, request.chat_uuid,
            ResourceType.CHAT,
            ActionTypification.UPDATE
        ):
            raise HasNotAccessToAction()

        entity = ChatCustomEntity(uuid=request.chat_uuid)

        await UpdateChatCustomResponse(entity=self._chat_custom_protocol.save(entity))

    async def get_chat_custom(self, chat_uuid: str) -> Optional[ChatCustomEntity]:
        return await self._chat_custom_protocol.get(SqlQuery().add_filter(ChatCustomFields.UUID, chat_uuid))
