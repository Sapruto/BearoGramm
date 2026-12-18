from typing import Optional
from enum import Enum

from src.modules.chats.participants import PermissionService, get_permission_service
from src.modules.event_notification import EventNotificationService, get_notification_event_service


class ChatEventType(str, Enum):
    CREATE = "chat_created"
    UPDATE = "chat_update"
    DELETE = "chat_deleted"

    def __str__(self):
        return self.value


class NotificatorChatEvents:
    def __init__(self, participants: Optional[PermissionService] = None, notification_service: Optional[EventNotificationService] = None):
        self._participants = participants or get_permission_service()
        self._notification_service = notification_service or get_notification_event_service()

    async def notify_about_chat_event(self, chat_uuid: str, event_type: ChatEventType):
        participants = await self._participants.get_by_resource(chat_uuid)
        user_uuids = []
        for p in participants:
            user_uuids.append(p.user_uuid)

        await self._notification_service.notify_users(
            user_uuids=user_uuids or [],
            notification={
                "type": event_type.value,
                "data": {"chat_uuid": chat_uuid},
            }
        )


def get_notificator_chat_event() -> NotificatorChatEvents:
    return NotificatorChatEvents()
