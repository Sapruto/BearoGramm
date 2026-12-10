from typing import Optional, Protocol, List

from fastapi import UploadFile

from .exceptions import (
    ChecksFailed,
    HasNotChat,
)
from ..models.dto.requests import SendMessageRequest, UpdateMessageRequest
from ..models.dto.responses import (
    SendMessageResponse,
    GetMessagesResponse,
    UpdateMessageResponse,
    DeleteMessageResponse,
)
from ..models.entities.message_data_entity import MessageDataEntity
from ..models.entities.message_entity import MessageEntity

from src.modules.chats.core.models.entities.chat_entity import ChatEntity
from src.modules.chats.participants import (
    MessageAction,
    ResourceType,
    NotParticipant,
)
from src.core.logger import get_logger
from ..models.enums.extra_data_type import ExtraDataType
from ..models.extra_data import MediaExtraData
from src.modules.chats.reading.models.entities.chat_reading_entity import ChatReadingEntity
from ...media.models.dto import UploadMediaResponse
from ...media.models.enums import MediaType

logger = get_logger(__name__)


class PermissionProtocol(Protocol):
    async def validate(
        self,
        user_uuid: str,
        resource_uuid: str,
        resource_type: ResourceType,
        action: Optional[MessageAction] = None,
    ) -> bool:
        pass


class ChatProtocol(Protocol):
    async def exists_by_chat_uuid(self, chat_uuid: str) -> bool:
        pass


class MessageProtocol(Protocol):
    async def send_message(
        self, request: SendMessageRequest, user_uuid: str
    ) -> SendMessageResponse:
        pass

    async def update_message(
        self, request: UpdateMessageRequest, user_uuid: str
    ) -> UpdateMessageResponse:
        pass

    async def delete_message(
        self, message_uuid: str, user_uuid: str
    ) -> DeleteMessageResponse:
        pass

    async def get_message(
        self, message_uuid: str, user_uuid: str
    ) -> MessageEntity:
        pass

    async def get_messages(
        self,
        chat_uuid: str,
        limit: int,
        offset: int,
        user_uuid: str,
        show_new: bool,
    ) -> GetMessagesResponse:
        pass

    async def get_around_message(
        self,
        message_uuid: str,
        user_uuid: str,
        span_start: int,
        span_end: int,
    ) -> GetMessagesResponse:
        pass

    async def get_messages_before(
        self, before_uuid: str, limit: int, user_uuid: str
    ) -> GetMessagesResponse:
        pass

    async def get_messages_after(
        self, after_uuid: str, limit: int, user_uuid: str
    ) -> GetMessagesResponse:
        pass

    async def count_messages_after(
        self, chat_uuid: str, after_uuid: Optional[str]
    ) -> int:
        pass


class MarkReadProtocol(Protocol):
    async def mark_read(
        self,
        chat_uuid: str,
        user_uuid: str,
        last_read_message_uuid: Optional[str],
    ) -> ChatReadingEntity:
        pass


class MediaProtocol(Protocol):
    async def upload_media_and_add_ptr(
            self,
            content: bytes,
            filename: str,
            media_type: MediaType,
            content_type: str,
            is_server_file: bool = False,
    ) -> UploadMediaResponse:
        pass

    async def remove_ptr(self, media_uuid: str) -> bool:
        pass


class MessageUseCases:
    def __init__(
        self,
        permission_protocol: PermissionProtocol,
        chat_protocol: ChatProtocol,
        message_protocol: MessageProtocol,
        mark_read_protocol: MarkReadProtocol,
        media_protocol: MediaProtocol,
    ):
        self._permission_protocol = permission_protocol
        self._chat_protocol = chat_protocol
        self._message_protocol = message_protocol
        self._mark_read_protocol = mark_read_protocol
        self._media_protocol = media_protocol

    async def _check_access(
        self, chat_uuid: str, user_uuid: str, action: MessageAction
    ) -> None:
        has_chat = await self._chat_protocol.exists_by_chat_uuid(chat_uuid)
        if not has_chat:
            raise HasNotChat()
        try:
            ok = await self._permission_protocol.validate(
                user_uuid, chat_uuid, ResourceType.CHAT, action
            )
        except NotParticipant:
            raise NotParticipant()
        if not ok:
            raise ChecksFailed()

    async def _mini_upload(self, files: Optional[List[UploadFile]]) -> Optional[MessageDataEntity]:
        if files:
            #TODO 2 rename MEDIA_EXTRA_DATA to ATTACHEMENT, becaus this may be all files
            attachment_uuids = []
            for file in files:
                media_dto = await self._media_protocol.upload_media_and_add_ptr(
                    content=await file.read(),
                    filename=file.filename or "file",
                    media_type=MediaType.ATTACHMENT,
                    content_type=file.content_type
                )
                if media_dto:
                    if media_dto.media:
                        attachment_uuids.append(media_dto.media.uuid)
            extra_data = MessageDataEntity(
                extra_data_type=ExtraDataType.MEDIA,
                payload=MediaExtraData(
                    media_uuids=attachment_uuids
                )
            )
            return extra_data
        return None

    async def send_message(
        self, request: SendMessageRequest, user_uuid: str
    ) -> SendMessageResponse:
        await self._check_access(request.chat_uuid, user_uuid, MessageAction.CREATE)

        #TODO 1 do transactions and atomic with unit of work
        request.extra_data = await self._mini_upload(request.files)

        #TODO 3 message_uuid in extra_data add in _message_protocol, this so stuped and we need refactor api

        response = await self._message_protocol.send_message(request, user_uuid)
        await self._mark_read_protocol.mark_read(
            response.message_entity.chat_uuid,
            response.message_entity.user_uuid,
            response.message_entity.uuid
        )
        return response

    async def update_message(
        self, request: UpdateMessageRequest, user_uuid: str
    ) -> UpdateMessageResponse:
        message = await self._message_protocol.get_message(
            request.message_uuid, user_uuid
        )

        for uuid in request.to_remove_file_uuids or []:
            await self._media_protocol.remove_ptr(uuid)

        request.extra_data = await self._mini_upload(request.to_add_files)

        await self._check_access(message.chat_uuid, user_uuid, MessageAction.UPDATE)
        return await self._message_protocol.update_message(request, user_uuid)

    async def delete_message(
        self, message_uuid: str, user_uuid: str
    ) -> DeleteMessageResponse:
        message = await self._message_protocol.get_message(message_uuid, user_uuid)

        await self._check_access(message.chat_uuid, user_uuid, MessageAction.DELETE)

        if message.extra_data and ExtraDataType.MEDIA == message.extra_data.extra_data_type:
            for media_uuid in message.extra_data.payload.media_uuids:
                await self._media_protocol.remove_ptr(media_uuid)

        response = (await self._message_protocol.get_messages_before(
                message.uuid, 1,
                message.user_uuid
            )
        )
        new_message_last_uuid = None
        if len(response.messages) > 0:
            new_message_last_uuid = response.messages[0].uuid

        result = await self._message_protocol.delete_message(message_uuid, user_uuid)
        await self._mark_read_protocol.mark_read(message.chat_uuid, message.user_uuid, new_message_last_uuid)
        return result

    async def get_message(
        self, message_uuid: str, user_uuid: str
    ) -> MessageEntity:
        message = await self._message_protocol.get_message(message_uuid, user_uuid)
        await self._check_access(message.chat_uuid, user_uuid, MessageAction.GET)
        return message

    async def get_messages(
            self,
            chat_uuid: str,
            limit: int,
            offset: int,
            user_uuid: str,
            show_new: bool,
    ) -> GetMessagesResponse:
        await self._check_access(chat_uuid, user_uuid, MessageAction.GET)
        return await self._message_protocol.get_messages(
            chat_uuid, limit, offset, user_uuid, show_new
        )

    async def get_around_message(
        self,
        message_uuid: str,
        user_uuid: str,
        span_start: int,
        span_end: int,
    ) -> GetMessagesResponse:
        return await self._message_protocol.get_around_message(
            message_uuid=message_uuid,
            user_uuid=user_uuid,
            span_start=span_start,
            span_end=span_end,
        )

    async def get_messages_before(
        self, before_uuid: str, limit: int, user_uuid: str
    ) -> GetMessagesResponse:
        return await self._message_protocol.get_messages_before(
            before_uuid=before_uuid,
            limit=limit,
            user_uuid=user_uuid,
        )

    async def get_messages_after(
        self, after_uuid: str, limit: int, user_uuid: str
    ) -> GetMessagesResponse:
        return await self._message_protocol.get_messages_after(
            after_uuid=after_uuid,
            limit=limit,
            user_uuid=user_uuid,
        )

    async def count_messages_after(
            self, chat_uuid: str, after_uuid: Optional[str]
    ) -> int:
        return await self._message_protocol.count_messages_after(
            chat_uuid=chat_uuid,
            after_uuid=after_uuid,
        )
