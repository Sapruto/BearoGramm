from typing import Protocol, List, Tuple, Optional, Dict

from src.modules.profiles_custom.models.dto.profile_custom_responses import GetProfileResponse
from .group_models import (
    GroupChatResponse,
    GroupChatPreview,
    GroupParticipantResponse,
)
from ..base.exceptions import ChatNotFoundError, UserNotParticipantError, PermissionDeniedError
from src.modules.chats.core.models.entities.chat_entity import ChatEntity
from src.modules.chats.core.base.notify_chat_event import ChatEventType
from src.modules.chats.participants import ChatAction
from src.modules.chats.participants.models.enums import ResourceType, ActionTypification
from src.modules.chats.participants.models.entities.participant_entity import ParticipantEntity
from src.modules.chats.participants.models.entities.permission import Permission
from .group_exceptions import (
    GroupChatTitleRequiredError,
    InvalidGroupParticipantsError,
)


class GroupProtocol(Protocol):
    async def create_chat(
            self,
            user_uuid: str,
            uuids: List[str],
            permissions_map: Optional[Dict[str, List[Permission]]] = None,
            context: Optional[Dict] = None,
    ) -> ChatEntity:
        pass

    async def update_group_chat(
            self,
            chat_uuid: str,
            title: Optional[str] = None,
    ) -> Optional[ChatEntity]:
        pass

    async def add_participant(
            self,
            chat_uuid: str,
            user_uuid: str,
            permissions: Optional[List[Permission]] = None,
    ) -> None:
        pass

    async def remove_participant(
            self,
            chat_uuid: str,
            user_uuid: str,
    ) -> None:
        pass

    async def update_participant_permissions(
            self,
            chat_uuid: str,
            user_uuid: str,
            permissions: List[Permission],
    ) -> None:
        pass

    async def get_chat_by_uuid(self, chat_uuid: str) -> Optional[ChatEntity]:
        pass

    async def get_user_chats(
            self,
            user_uuid: str,
            limit: int,
            offset: int,
    ) -> Tuple[List[ChatEntity], int]:
        pass

    async def delete_chat_by_uuid(self, chat_uuid: str) -> int:
        pass

    async def get_participants(self, chat_uuid: str) -> List[ParticipantEntity]:
        pass

    async def get_participants_bulk(
            self,
            chat_uuids: List[str]
    ) -> Dict[str, List[ParticipantEntity]]:
        pass

    async def notify(self, chat_uuid: str, event_type: ChatEventType) -> None:
        pass


class GroupPermissionProtocol(Protocol):
    async def create(
            self,
            user_uuid: str,
            resource_uuid: str,
            resource_type: ResourceType,
            permissions: Optional[List[Permission]] = None
    ) -> ParticipantEntity:
        pass

    async def get_by_user_resource(
            self,
            user_uuid: str,
            resource_uuid: str,
            resource_type: ResourceType
    ) -> Optional[ParticipantEntity]:
        pass

    async def get_by_resource(
            self,
            resource_uuid: str
    ) -> List[ParticipantEntity]:
        pass

    async def get_by_resources(
            self,
            resource_uuids: List[str],
            resource_type: Optional[ResourceType] = None,
    ) -> Dict[str, List[ParticipantEntity]]:
        pass

    async def update(
            self,
            uuid: str,
            permissions: List[Permission]
    ) -> ParticipantEntity:
        pass

    async def delete(
            self,
            uuid: str
    ) -> bool:
        pass

    async def validate(
            self,
            user_uuid: str,
            resource_uuid: str,
            resource_type: ResourceType,
            action: Optional[ActionTypification] = None,
    ) -> bool:
        pass


class GroupProfileProtocol(Protocol):
    async def get_me_profile_response(
            self,
            profile_uuid: Optional[str] = None,
            user_uuid: Optional[str] = None,
    ) -> GetProfileResponse:
        pass

    async def get_responses_by_user_uuids(
            self, user_uuids: List[str]
    ) -> Dict[str, GetProfileResponse]:
        pass


class GroupChatReadingProtocol(Protocol):
    async def get_unread_count(self, chat_uuid: str, user_uuid: str) -> int:
        pass


class GroupUseCases:
    def __init__(
            self,
            group_protocol: GroupProtocol,
            permission_protocol: GroupPermissionProtocol,
            profile_protocol: GroupProfileProtocol,
            chat_reading_protocol: GroupChatReadingProtocol,
    ):
        self._group = group_protocol
        self._permission = permission_protocol
        self._profile = profile_protocol
        self._reading = chat_reading_protocol

    async def _ensure_participant(self, user_uuid: str, chat_uuid: str) -> None:
        is_participant = await self._permission.validate(
            user_uuid=user_uuid,
            resource_uuid=chat_uuid,
            resource_type=ResourceType.CHAT,
        )
        if not is_participant:
            raise UserNotParticipantError(user_uuid, chat_uuid)

    async def _ensure_action(
            self,
            user_uuid: str,
            chat_uuid: str,
            action: ActionTypification,
    ) -> None:
        allowed = await self._permission.validate(
            user_uuid=user_uuid,
            resource_uuid=chat_uuid,
            resource_type=ResourceType.CHAT,
            action=action,
        )
        if not allowed:
            raise PermissionDeniedError(user_uuid, action, chat_uuid)

    async def _build_participants(
            self,
            participants: List[ParticipantEntity],
    ) -> List[GroupParticipantResponse]:
        user_uuids = [p.user_uuid for p in participants]
        profiles = await self._profile.get_responses_by_user_uuids(user_uuids)
        return [
            GroupParticipantResponse(
                user_uuid=p.user_uuid,
                profile=profiles.get(p.user_uuid),
                permissions=p.permissions,
                joined_at=getattr(p, "created_at", None),
            )
            for p in participants
        ]

    async def create_chat(
            self,
            owner_uuid: str,
            title: str,
            participant_uuids: List[str],
            permissions_map: Optional[Dict[str, List[Permission]]] = None,
    ) -> GroupChatResponse:
        if not title:
            raise GroupChatTitleRequiredError()
        if len(set(participant_uuids)) < 2:
            raise InvalidGroupParticipantsError(
                "Group chat must have at least 2 unique participants"
            )

        context = {"title": title, "owner_uuid": owner_uuid}
        chat = await self._group.create_chat(
            user_uuid=owner_uuid,
            uuids=participant_uuids,
            permissions_map=permissions_map,
            context=context,
        )
        participants = await self._group.get_participants(chat.uuid)
        return GroupChatResponse(
            uuid=chat.uuid,
            title=chat.title,
            owner_uuid=getattr(chat, "owner_uuid", owner_uuid),
            participants=await self._build_participants(participants),
            created_at=chat.created_at,
            updated_at=chat.updated_at,
        )

    async def get_chat(
            self,
            chat_uuid: str,
            user_uuid: str,
    ) -> GroupChatResponse:
        chat = await self._group.get_chat_by_uuid(chat_uuid)
        if not chat:
            raise ChatNotFoundError(chat_uuid)

        await self._ensure_participant(user_uuid, chat_uuid)

        participants = await self._group.get_participants(chat_uuid)
        return GroupChatResponse(
            uuid=chat.uuid,
            title=chat.title,
            owner_uuid=getattr(chat, "owner_uuid", None),
            participants=await self._build_participants(participants),
            created_at=chat.created_at,
            updated_at=chat.updated_at,
        )

    async def get_user_group_chats(
            self,
            user_uuid: str,
            limit: int = 50,
            offset: int = 0,
    ) -> Tuple[List[GroupChatPreview], int]:
        chats, total = await self._group.get_user_chats(
            user_uuid=user_uuid,
            limit=limit,
            offset=offset,
        )
        if not chats:
            return [], total

        chat_uuids = [c.uuid for c in chats]
        participants_by_chat = await self._group.get_participants_bulk(chat_uuids)

        all_user_uuids: set[str] = set()
        for participants in participants_by_chat.values():
            for p in participants:
                all_user_uuids.add(p.user_uuid)

        profiles_by_uuid = await self._profile.get_responses_by_user_uuids(
            list(all_user_uuids)
        )

        previews: List[GroupChatPreview] = []
        for chat in chats:
            participants = participants_by_chat.get(chat.uuid, [])
            preview_participants = [
                GroupParticipantResponse(
                    user_uuid=p.user_uuid,
                    profile=profiles_by_uuid.get(p.user_uuid),
                    permissions=p.permissions,
                )
                for p in participants[:5]
            ]
            previews.append(
                GroupChatPreview(
                    uuid=chat.uuid,
                    title=chat.title,
                    owner_uuid=getattr(chat, "owner_uuid", None),
                    participants_count=len(participants),
                    participants_preview=preview_participants,
                    created_at=chat.created_at,
                    updated_at=chat.updated_at,
                    last_message_at=chat.last_message_at,
                    unread_count=await self._reading.get_unread_count(
                        chat.uuid, user_uuid
                    ),
                )
            )
        return previews, total

    async def update_chat(
            self,
            chat_uuid: str,
            actor_uuid: str,
            title: Optional[str] = None,
    ) -> GroupChatResponse:
        chat = await self._group.get_chat_by_uuid(chat_uuid)
        if not chat:
            raise ChatNotFoundError(chat_uuid)

        await self._ensure_action(actor_uuid, chat_uuid, ChatAction.UPDATE)

        if title is not None and not title.strip():
            raise GroupChatTitleRequiredError()

        updated = await self._group.update_group_chat(
            chat_uuid=chat_uuid,
            title=title,
        )
        if not updated:
            raise ChatNotFoundError(chat_uuid)

        participants = await self._group.get_participants(chat_uuid)
        return GroupChatResponse(
            uuid=updated.uuid,
            title=updated.title,
            owner_uuid=getattr(updated, "owner_uuid", None),
            participants=await self._build_participants(participants),
            created_at=updated.created_at,
            updated_at=updated.updated_at,
        )

    async def delete_chat(
            self,
            chat_uuid: str,
            user_uuid: str,
    ) -> bool:
        await self._ensure_participant(user_uuid, chat_uuid)
        await self._ensure_action(user_uuid, chat_uuid, ChatAction.DELETE)

        chat = await self._group.get_chat_by_uuid(chat_uuid)
        if not chat:
            raise ChatNotFoundError(chat_uuid)

        deleted_count = await self._group.delete_chat_by_uuid(chat_uuid)
        await self._group.notify(chat_uuid, ChatEventType.DELETE)
        return deleted_count > 0

    async def add_participant(
            self,
            chat_uuid: str,
            actor_uuid: str,
            user_uuid: str,
            permissions: Optional[List[Permission]] = None,
    ) -> None:
        chat = await self._group.get_chat_by_uuid(chat_uuid)
        if not chat:
            raise ChatNotFoundError(chat_uuid)

        await self._ensure_action(actor_uuid, chat_uuid, ChatAction.MANAGE)
        await self._group.add_participant(
            chat_uuid=chat_uuid,
            user_uuid=user_uuid,
            permissions=permissions,
        )

    async def remove_participant(
            self,
            chat_uuid: str,
            actor_uuid: str,
            user_uuid: str,
    ) -> None:
        chat = await self._group.get_chat_by_uuid(chat_uuid)
        if not chat:
            raise ChatNotFoundError(chat_uuid)

        await self._ensure_action(actor_uuid, chat_uuid, ChatAction.MANAGE)
        await self._group.remove_participant(
            chat_uuid=chat_uuid,
            user_uuid=user_uuid,
        )

    async def update_participant_permissions(
            self,
            chat_uuid: str,
            actor_uuid: str,
            user_uuid: str,
            permissions: List[Permission],
    ) -> None:
        chat = await self._group.get_chat_by_uuid(chat_uuid)
        if not chat:
            raise ChatNotFoundError(chat_uuid)

        await self._ensure_action(actor_uuid, chat_uuid, ChatAction.MANAGE)
        await self._group.update_participant_permissions(
            chat_uuid=chat_uuid,
            user_uuid=user_uuid,
            permissions=permissions,
        )
