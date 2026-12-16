import json
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, status, Path, Query, UploadFile, File, Form

from src.core.logger import get_logger

from .message_router_names import MessageRoutes
from ..core.exceptions import (
    EmptyMessage,
    HasNotChat,
    ChecksFailed,
    MessageNotFoundError,
    MessageNotOwnedByUserError, MultipleExtraData,
)
from ..core.repositories.message_repository import get_message_repository
from ..core.services.notify_message_event import get_notificator_message_event
from ..core.use_cases import MessageUseCases
from ..models.dto.requests import (
    SendMessageRequest,
    UpdateMessageRequest,
)
from ..models.dto.responses import (
    SendMessageResponse,
    GetMessagesResponse,
    UpdateMessageResponse,
    DeleteMessageResponse,
)
from src.modules.chats.reading.core.services.chat_reading_service import get_chat_reading_service
from src.modules.chats.participants import get_permission_service, NotParticipant
from ...chats.core.base.chat_repository import get_chat_repository
from ...media.core.exceptions import InvalidMedia, NotFoundError
from ...media.core.services.media_service import get_media_service

from src.modules.messages.extra_data.core.factory.extra_data_router import extra_data_router
from ...user.core.api.login_required import get_current_user_depends
from ...user.core.models.entities.user_entity import UserEntity

logger = get_logger(__name__)

message_router = APIRouter(prefix=MessageRoutes.base, tags=["messages"])
message_router.include_router(extra_data_router)


def get_use_cases() -> MessageUseCases:
    repository = get_message_repository()
    return MessageUseCases(
        permission_protocol=get_permission_service(),
        chat_protocol=get_chat_repository(),
        mark_read_protocol=get_chat_reading_service(
            message_service=repository,
        ),
        media_protocol=get_media_service(),
        message_repository=repository,
        notify_service=get_notificator_message_event(),
    )


@message_router.post(MessageRoutes.send_message, response_model=SendMessageResponse)
async def send_message(
    chat_uuid: str = Form(...),
    message_text: Optional[str] = Form(None),
    is_stated: Optional[bool] = Form(None),
    extra_data: Optional[str] = Form(None),
    references: str = Form("[]"),
    files: Optional[List[UploadFile]] = File(None),
    use_case: MessageUseCases = Depends(get_use_cases),
    current_user: UserEntity = Depends(get_current_user_depends()),
):
    try:
        request = SendMessageRequest(
            chat_uuid=chat_uuid,
            message_text=message_text,
            is_stated=is_stated,
            extra_data=json.loads(extra_data) if extra_data else None,
            references=json.loads(references),
            files=files or None,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    try:
        return await use_case.send_message(request, current_user.uuid)
    except EmptyMessage as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except InvalidMedia:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid media")
    except MultipleExtraData:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Multiple extra data")
    except HasNotChat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    except (NotParticipant, ChecksFailed):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    except Exception as e:
        logger.error(f"Error in send_message: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@message_router.put(MessageRoutes.update_message, response_model=UpdateMessageResponse)
async def update_message(
    message_uuid: str,
    message_text: Optional[str] = Form(None),
    extra_data: Optional[str] = Form(None),
    clear_extra_data: bool = Form(False),
    to_add_files: Optional[List[UploadFile]] = File(None),
    to_remove_file_uuids: Optional[str] = Form(None),
    use_case: MessageUseCases = Depends(get_use_cases),
    current_user: UserEntity = Depends(get_current_user_depends()),
):
    try:
        request = UpdateMessageRequest(
            message_uuid=message_uuid,
            message_text=message_text,
            extra_data=json.loads(extra_data) if extra_data else None,
            clear_extra_data=clear_extra_data,
            to_add_files=to_add_files or None,
            to_remove_file_uuids=json.loads(to_remove_file_uuids) if to_remove_file_uuids else None,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)
        )

    try:
        return await use_case.update_message(request, current_user.uuid)
    except MessageNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")
    except InvalidMedia:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid media")
    except HasNotChat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    except (NotParticipant, ChecksFailed, MessageNotOwnedByUserError):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    except Exception as e:
        logger.error(f"Error in update_message: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@message_router.delete(MessageRoutes.delete_message, response_model=DeleteMessageResponse)
async def delete_message(
    message_uuid: str = Path(..., description="UUID of message"),
    use_case: MessageUseCases = Depends(get_use_cases),
    current_user: UserEntity = Depends(get_current_user_depends()),
):
    try:
        return await use_case.delete_message(message_uuid, current_user.uuid)
    except MessageNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")
    except HasNotChat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    except (NotParticipant, ChecksFailed, MessageNotOwnedByUserError):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    except Exception as e:
        logger.error(f"Error in delete_message: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@message_router.get(MessageRoutes.get_messages + "/{chat_uuid}", response_model=GetMessagesResponse)
async def get_messages(
    chat_uuid: str = Path(..., description="UUID of chat"),
    limit: int = Query(default=10, ge=1, le=100, description="Count of Message"),
    offset: int = Query(default=0, ge=0, description="Offset"),
    show_new: bool = Query(
        default=True,
        description="If this = false, we must show a f*cking old messages else new",
    ),
    use_case: MessageUseCases = Depends(get_use_cases),
    current_user: UserEntity = Depends(get_current_user_depends()),
):
    try:
        return await use_case.get_messages(
            chat_uuid=chat_uuid,
            limit=limit,
            offset=offset,
            show_new=show_new,
            user_uuid=current_user.uuid
        )
    except HasNotChat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    except (NotParticipant, ChecksFailed):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    except Exception as e:
        logger.error(f"Error in get_messages: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@message_router.get(
    MessageRoutes.get_around_message,
    response_model=GetMessagesResponse,
)
async def get_around_message(
    message_uuid: str = Path(..., description="UUID of target message"),
    span_start: int = Query(default=-10, le=0),
    span_end: int = Query(default=10, ge=0),
    use_case: MessageUseCases = Depends(get_use_cases),
    current_user: UserEntity = Depends(get_current_user_depends()),
):
    try:
        return await use_case.get_around_message(
            message_uuid=message_uuid,
            user_uuid=current_user.uuid,
            span_start=span_start,
            span_end=span_end,
        )
    except MessageNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    except HasNotChat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    except (NotParticipant, ChecksFailed):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    except Exception as e:
        logger.error(f"Error in get_around_message: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@message_router.get(
    MessageRoutes.get_messages_before,
    response_model=GetMessagesResponse,
)
async def get_messages_before(
    message_uuid: str = Path(..., description="UUID of the boundary message"),
    limit: int = Query(default=10, ge=1, le=100, description="Count of messages"),
    use_case: MessageUseCases = Depends(get_use_cases),
    current_user: UserEntity = Depends(get_current_user_depends()),
):
    try:
        return await use_case.get_messages_before(
            before_uuid=message_uuid,
            limit=limit,
            user_uuid=current_user.uuid,
        )
    except MessageNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    except HasNotChat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    except (NotParticipant, ChecksFailed):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    except Exception as e:
        logger.error(f"Error in get_messages_before: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@message_router.get(
    MessageRoutes.get_messages_after,
    response_model=GetMessagesResponse,
)
async def get_messages_after(
    message_uuid: str = Path(..., description="UUID of the boundary message"),
    limit: int = Query(default=10, ge=1, le=100, description="Count of messages"),
    use_case: MessageUseCases = Depends(get_use_cases),
    current_user: UserEntity = Depends(get_current_user_depends()),
):
    try:
        return await use_case.get_messages_after(
            after_uuid=message_uuid,
            limit=limit,
            user_uuid=current_user.uuid,
        )
    except MessageNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    except HasNotChat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    except (NotParticipant, ChecksFailed):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    except Exception as e:
        logger.error(f"Error in get_messages_after: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
