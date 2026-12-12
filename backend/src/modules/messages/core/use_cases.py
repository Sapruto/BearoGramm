from datetime import datetime, timezone
from typing import Optional, Protocol, List

from fastapi import UploadFile

from src.core.settings import Settings
from src.general.uow.unit_of_work import UnitOfWork
from src.general.uow.uow_mixin import UowMixin
from src.general.uow.uow_protocol import UowProtocol
from .exceptions import (
    ChecksFailed,
    HasNotChat,
    DatabaseSaveFailed,
    DatabaseUpdateFailed,
    DatabaseDeleteFailed,
    EmptyMessage,
    MessageNotFoundError,
    MessageNotOwnedByUserError, MultipleExtraData,
)
from .repositories.message_repository import MessageRepository
from .services.notify_message_event import NotificatorMessageEvents, MessageEventType
from ..models.dto.requests import SendMessageRequest, UpdateMessageRequest
from ..models.dto.responses import (
    SendMessageResponse,
    GetMessagesResponse,
    UpdateMessageResponse,
    DeleteMessageResponse,
)
from ..models.entities.message_data_entity import MessageDataEntity
from ..models.entities.message_entity import MessageEntity, MessageFields
from src.modules.messages.extra_data.extra_data_type import ExtraDataType
from src.modules.messages.extra_data.extra_data import MediaExtraData
from ..models.message_load_options import MessageLoadOptions

from src.general.repository.sql.sql_query import SqlQuery
from src.modules.chats.participants import MessageAction, ResourceType
from src.modules.chats.reading.models.entities.chat_reading_entity import ChatReadingEntity
from src.core.logger import get_logger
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


class MarkReadProtocol(Protocol):
    @property
    def uow_mixins(self) -> List[UowMixin]:
        pass

    async def mark_read(
        self,
        chat_uuid: str,
        user_uuid: str,
        last_read_message_uuid: Optional[str],
    ) -> ChatReadingEntity:
        pass


class MediaProtocol(UowProtocol, Protocol):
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
    _max_limit = Settings.MESSAGES.MAX_LIMIT

    def __init__(
        self,
        permission_protocol: PermissionProtocol,
        chat_protocol: ChatProtocol,
        mark_read_protocol: MarkReadProtocol,
        media_protocol: MediaProtocol,
        message_repository: MessageRepository,
        notify_service: NotificatorMessageEvents,
    ):
        self._permission_protocol = permission_protocol
        self._chat_protocol = chat_protocol
        self._mark_read_protocol = mark_read_protocol
        self._media_protocol = media_protocol
        self._message_repository = message_repository
        self._notify_service = notify_service

    async def _check_access(
        self, chat_uuid: str, user_uuid: str, action: MessageAction
    ) -> None:
        if not await self._chat_protocol.exists_by_chat_uuid(chat_uuid):
            raise HasNotChat()
        ok = await self._permission_protocol.validate(
            user_uuid, chat_uuid, ResourceType.CHAT, action
        )
        if not ok:
            raise ChecksFailed()

    async def _get_message_or_raise(
        self, message_uuid: str, load_options: MessageLoadOptions
    ) -> MessageEntity:
        message = await self._message_repository.get_by_uuid(
            message_uuid, load_options=load_options
        )
        if not message:
            raise MessageNotFoundError()
        return message

    async def _get_own_message(
        self, message_uuid: str, user_uuid: str, action: MessageAction
    ) -> MessageEntity:
        message = await self._get_message_or_raise(
            message_uuid, MessageLoadOptions(extra=True)
        )
        await self._check_access(message.chat_uuid, user_uuid, action)
        if message.user_uuid != user_uuid:
            raise MessageNotOwnedByUserError()
        return message

    async def _get_around(
        self, target: MessageEntity, span_start: int, span_end: int
    ) -> GetMessagesResponse:
        messages = await self._message_repository.get_around(
            chat_uuid=target.chat_uuid,
            message_uuid=target.uuid,
            created_at=target.created_at,
            span_start=span_start,
            load_options=MessageLoadOptions(extra=True, references=True, user=True),
        )
        return GetMessagesResponse(messages=list(messages))

    async def _mini_upload(
        self, files: Optional[List[UploadFile]]
    ) -> Optional[MessageDataEntity]:
        if not files:
            return None

        attachment_uuids = []
        for file in files:
            media_dto = await self._media_protocol.upload_media_and_add_ptr(
                content=await file.read(),
                filename=file.filename or "file",
                media_type=MediaType.ATTACHMENT,
                content_type=file.content_type,
            )
            if media_dto and media_dto.media:
                attachment_uuids.append(media_dto.media.uuid)

        return MessageDataEntity(
            extra_data_type=ExtraDataType.MEDIA,
            payload=MediaExtraData(media_uuids=attachment_uuids),
        )

    async def send_message(
        self, request: SendMessageRequest, user_uuid: str
    ) -> SendMessageResponse:
        await self._check_access(request.chat_uuid, user_uuid, MessageAction.CREATE)

        mixins: List[UowMixin] = [self._message_repository, self._media_protocol] + self._mark_read_protocol.uow_mixins
        async with UnitOfWork(*mixins):
            media_extra_data = await self._mini_upload(request.files)
            if media_extra_data and request.extra_data:
                raise MultipleExtraData()

            if not request.message_text and not request.extra_data and not media_extra_data:
                raise EmptyMessage()

            entity = MessageEntity(
                chat_uuid=request.chat_uuid,
                message_text=request.message_text or "",
                has_extra_data=request.extra_data is not None,
                extra_data=request.extra_data or media_extra_data,
                references=request.references,
                is_stated=request.is_stated or False,
                user_uuid=user_uuid,
                created_at=datetime.now(timezone.utc),
            )
            if entity.extra_data is not None:
                entity.extra_data = entity.extra_data.with_message_uuid(entity.uuid)

            saved_entity = await self._message_repository.save_with_relations(entity)
            if not saved_entity:
                raise DatabaseSaveFailed()

            await self._notify_service.notify_about_message_event(
                message=saved_entity,
                event_type=MessageEventType.CREATE,
            )
            await self._mark_read_protocol.mark_read(
                saved_entity.chat_uuid,
                saved_entity.user_uuid,
                saved_entity.uuid,
            )
            return SendMessageResponse(message_entity=saved_entity)

    async def update_message(
        self, request: UpdateMessageRequest, user_uuid: str
    ) -> UpdateMessageResponse:
        message = await self._get_own_message(
            request.message_uuid, user_uuid, MessageAction.UPDATE
        )
        mixins: List[UowMixin] = [self._message_repository, self._media_protocol] + self._mark_read_protocol.uow_mixins
        async with UnitOfWork(*mixins):
            for media_uuid in request.to_remove_file_uuids or []:
                await self._media_protocol.remove_ptr(media_uuid)
            media_extra_data = await self._mini_upload(request.to_add_files)

            if media_extra_data and request.extra_data:
                raise MultipleExtraData()

            if request.message_text is not None:
                message.message_text = request.message_text

            if request.extra_data is not None:
                message.extra_data = request.extra_data
            elif request.clear_extra_data:
                message.extra_data = None

            message.updated_at = datetime.now(timezone.utc)

            saved_entity = await self._message_repository.update(message)
            if not saved_entity:
                raise DatabaseUpdateFailed()

            await self._notify_service.notify_about_message_event(
                message=saved_entity,
                event_type=MessageEventType.UPDATE,
            )
            return UpdateMessageResponse(message_entity=saved_entity)

    async def delete_message(
        self, message_uuid: str, user_uuid: str
    ) -> DeleteMessageResponse:
        message = await self._get_own_message(
            message_uuid, user_uuid, MessageAction.DELETE
        )

        mixins: List[UowMixin] = [self._message_repository, self._media_protocol] + self._mark_read_protocol.uow_mixins
        async with UnitOfWork(*mixins):
            if message.extra_data and message.extra_data.extra_data_type == ExtraDataType.MEDIA:
                for media_uuid in message.extra_data.payload.media_uuids:
                    await self._media_protocol.remove_ptr(media_uuid)

            previous = await self._get_around(message, span_start=1, span_end=0)
            new_last_uuid = previous.messages[0].uuid if previous.messages else None

            if not await self._message_repository.delete_by_uuid(message_uuid):
                raise DatabaseDeleteFailed()

            await self._notify_service.notify_about_message_event(
                message=message,
                event_type=MessageEventType.DELETE,
            )
            await self._mark_read_protocol.mark_read(
                message.chat_uuid, message.user_uuid, new_last_uuid
            )
            return DeleteMessageResponse()

    async def get_message(self, message_uuid: str, user_uuid: str) -> MessageEntity:
        message = await self._get_message_or_raise(
            message_uuid,
            MessageLoadOptions(extra=True, references=True, user=True),
        )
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

        query = SqlQuery[MessageFields]()
        query.add_filter(MessageFields.CHAT_UUID, chat_uuid)
        query.limit = min(limit, self._max_limit)
        query.offset = offset
        query.add_order_by(MessageFields.CREATED_AT, "desc" if show_new else "asc")

        messages = await self._message_repository.get_all_with_options(
            query,
            load_options=MessageLoadOptions(extra=True, references=True, user=True),
        )
        return GetMessagesResponse(messages=list(messages))

    async def get_around_message(
        self,
        message_uuid: str,
        user_uuid: str,
        span_start: int,
        span_end: int,
    ) -> GetMessagesResponse:
        if span_start > 0:
            raise ValueError("span_start must be <= 0")
        if span_end < 0:
            raise ValueError("span_end must be >= 0")

        target = await self.get_message(message_uuid, user_uuid)

        left = min(-span_start, self._max_limit)
        right = min(span_end, self._max_limit - left)
        return await self._get_around(target, left, right)

    async def get_messages_before(
        self, before_uuid: str, limit: int, user_uuid: str
    ) -> GetMessagesResponse:
        return await self.get_around_message(
            message_uuid=before_uuid,
            user_uuid=user_uuid,
            span_start=-min(limit, self._max_limit),
            span_end=0,
        )

    async def get_messages_after(
        self, after_uuid: str, limit: int, user_uuid: str
    ) -> GetMessagesResponse:
        return await self.get_around_message(
            message_uuid=after_uuid,
            user_uuid=user_uuid,
            span_start=0,
            span_end=min(limit, self._max_limit),
        )

    async def count_messages_after(
        self, chat_uuid: str, after_uuid: Optional[str]
    ) -> int:
        after_created_at: Optional[datetime] = None
        if after_uuid:
            after_message = await self._message_repository.get_by_uuid(after_uuid)
            if after_message:
                after_created_at = after_message.created_at

        return await self._message_repository.count_messages_after(
            chat_uuid=chat_uuid,
            after_created_at=after_created_at,
        )
