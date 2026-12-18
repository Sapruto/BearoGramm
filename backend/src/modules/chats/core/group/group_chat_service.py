from typing import Optional, List, Tuple, Dict, Any

from src.general.repository.sql.sql_query import SqlQuery
from src.modules.chats.participants.models.enums import ResourceType
from src.modules.chats.participants import Permission, PermissionService, ChatAction, MessageAction

from .group_exceptions import (
    CannotRemoveLastParticipantError,
    ParticipantAlreadyExistsError,
    ParticipantNotFoundError,
    GroupChatTitleRequiredError,
)
from src.modules.chats.core.base.chat_repository import get_chat_repository, ChatRepository
from ..base.base_chat_service import BaseChatService
from ..base.exceptions import InvalidParticipantsError
from ..chat_types import ChatType
from src.modules.chats.core.base.notify_chat_event import (
    get_notificator_chat_event,
    NotificatorChatEvents,
    ChatEventType,
)
from src.modules.chats.core.models.entities.chat_entity import ChatFields, ChatEntity


class GroupChatService(BaseChatService):
    def __init__(
            self,
            repository: Optional[ChatRepository] = None,
            permission_service: Optional[PermissionService] = None,
            notify_service: Optional[NotificatorChatEvents] = None,
            max_limit: Optional[int] = None,
    ):
        self._notify_service = notify_service or get_notificator_chat_event()
        self._max_limit = max_limit or 50
        super().__init__(repository or get_chat_repository(), permission_service)

    def _get_chat_type(self) -> str:
        return ChatType.GROUP.value

    async def _validate_participants(self, participants: List[str]) -> None:
        if len(participants) < 2:
            raise InvalidParticipantsError(
                f"Group chat must have at least 2 participants, got {len(participants)}"
            )

    def _get_default_permissions(
            self,
            user_uuid: str,
            context: Optional[Dict[str, Any]] = None
    ) -> List[Permission]:
        is_owner = bool(context and context.get("owner_uuid") == user_uuid)
        permissions = [
            Permission(action=ChatAction.GET, enabled=True),
            Permission(action=MessageAction.CREATE, enabled=True),
            Permission(action=MessageAction.GET, enabled=True),
            Permission(action=MessageAction.UPDATE, enabled=True),
            Permission(action=MessageAction.DELETE, enabled=True),
        ]
        if is_owner:
            permissions.extend([
                Permission(action=ChatAction.CREATE, enabled=True),
                Permission(action=ChatAction.DELETE, enabled=True),
                Permission(action=ChatAction.MANAGE, enabled=True),
                Permission(action=ChatAction.UPDATE, enabled=True),
            ])
        return permissions

    def _resolve_permissions(
            self,
            user_uuid: str,
            permissions_map: Optional[Dict[str, List[Permission]]],
            context: Optional[Dict[str, Any]],
    ) -> List[Permission]:
        if permissions_map and user_uuid in permissions_map:
            return permissions_map[user_uuid]
        return self._get_default_permissions(user_uuid, context)

    async def create_chat(
            self,
            user_uuid: str,
            uuids: List[str],
            permissions_map: Optional[Dict[str, List[Permission]]] = None,
            context: Optional[Dict[str, Any]] = None,
    ) -> ChatEntity:
        context = context or {}
        if not context.get("title"):
            raise GroupChatTitleRequiredError()

        all_participants = list(dict.fromkeys([user_uuid, *uuids]))
        await self._validate_participants(all_participants)

        owner_uuid = context.get("owner_uuid", user_uuid)
        context["owner_uuid"] = owner_uuid

        chat = await super().create_chat(
            user_uuid=user_uuid,
            uuids=all_participants,
            permissions_map={
                uuid: self._resolve_permissions(uuid, permissions_map, context)
                for uuid in all_participants
            },
            context=context,
        )
        await self._notify_service.notify_about_chat_event(chat.uuid, ChatEventType.CREATE)
        return chat

    async def update_group_chat(
            self,
            chat_uuid: str,
            title: Optional[str] = None,
    ) -> Optional[ChatEntity]:
        chat = await self.get_chat_by_uuid(chat_uuid)
        if not chat:
            return None

        if title is not None:
            chat.title = title

        updated = await self._repository.update(chat)
        await self._notify_service.notify_about_chat_event(chat_uuid, ChatEventType.UPDATE)
        return updated

    async def add_participant(
            self,
            chat_uuid: str,
            user_uuid: str,
            permissions: Optional[List[Permission]] = None,
    ) -> None:
        chat = await self.get_chat_by_uuid(chat_uuid)
        if not chat:
            return

        existing = await self._permission_service.get_by_user_resource(
            user_uuid=user_uuid,
            resource_uuid=chat_uuid,
            resource_type=ResourceType.CHAT,
        )
        if existing:
            raise ParticipantAlreadyExistsError(user_uuid, chat_uuid)

        resolved = permissions or self._get_default_permissions(
            user_uuid,
            {"owner_uuid": getattr(chat, "owner_uuid", None)},
        )
        await self._permission_service.create(
            user_uuid=user_uuid,
            resource_uuid=chat_uuid,
            resource_type=ResourceType.CHAT,
            permissions=resolved,
        )
        await self._notify_service.notify_about_chat_event(chat_uuid, ChatEventType.UPDATE)

    async def remove_participant(
            self,
            chat_uuid: str,
            user_uuid: str,
    ) -> None:
        chat = await self.get_chat_by_uuid(chat_uuid)
        if not chat:
            return

        participants = await self._permission_service.get_by_resource(chat_uuid)
        if len(participants) <= 1:
            raise CannotRemoveLastParticipantError()

        participant = await self._permission_service.get_by_user_resource(
            user_uuid=user_uuid,
            resource_uuid=chat_uuid,
            resource_type=ResourceType.CHAT,
        )
        if not participant:
            raise ParticipantNotFoundError(user_uuid, chat_uuid)

        await self._permission_service.delete(participant.uuid)
        await self._notify_service.notify_about_chat_event(chat_uuid, ChatEventType.UPDATE)

    async def update_participant_permissions(
            self,
            chat_uuid: str,
            user_uuid: str,
            permissions: List[Permission],
    ) -> None:
        participant = await self._permission_service.get_by_user_resource(
            user_uuid=user_uuid,
            resource_uuid=chat_uuid,
            resource_type=ResourceType.CHAT,
        )
        if not participant:
            raise ParticipantNotFoundError(user_uuid, chat_uuid)

        await self._permission_service.update(
            uuid=participant.uuid,
            permissions=permissions,
        )
        await self._notify_service.notify_about_chat_event(chat_uuid, ChatEventType.UPDATE)

    async def get_chat_by_uuid(self, chat_uuid: str) -> Optional[ChatEntity]:
        query = SqlQuery[ChatFields]().add_filter(ChatFields.UUID, chat_uuid)
        return await self._repository.get(query)

    async def get_user_chats(
            self,
            user_uuid: str,
            limit: int,
            offset: int,
    ) -> Tuple[List[ChatEntity], int]:
        return await self._repository.get_user_chats(
            user_uuid=user_uuid,
            limit=min(self._max_limit, limit),
            offset=offset,
            show_new=True,
            chat_type=self._get_chat_type(),
        )

    async def delete_chat_by_uuid(self, chat_uuid: str) -> int:
        query = SqlQuery[ChatFields]().add_filter(ChatFields.UUID, chat_uuid)
        return await self._repository.delete(query)

    async def get_participants(self, chat_uuid: str) -> List:
        return await self._permission_service.get_by_resource(chat_uuid)

    async def get_participants_bulk(self, chat_uuids: List[str]) -> dict:
        return await self._permission_service.get_by_resources(
            resource_uuids=chat_uuids,
            resource_type=ResourceType.CHAT,
        )

    async def notify(self, chat_uuid: str, event_type: ChatEventType) -> None:
        await self._notify_service.notify_about_chat_event(chat_uuid, event_type)


def get_group_chat_service() -> GroupChatService:
    return GroupChatService()
