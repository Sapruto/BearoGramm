from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.modules.messages.core.repositories.message_repository import get_message_repository
from src.modules.profiles_custom.core.services.profile_custom_service import get_profile_custom_service
from src.modules.user.core.api.login_required import get_current_user_depends

from .group_chat_service import get_group_chat_service
from .group_models import (
    GroupChatResponse,
    GetGroupChatsResponse,
    CreateGroupChatRequest,
    UpdateGroupChatRequest,
    AddParticipantRequest,
    UpdateParticipantPermissionsRequest,
    DeleteGroupChatResponse,
    ParticipantActionResponse,
)
from .use_cases import GroupUseCases
from .group_exceptions import (
    GroupChatTitleRequiredError,
    InvalidGroupParticipantsError,
    ParticipantAlreadyExistsError,
    ParticipantNotFoundError,
    CannotRemoveLastParticipantError,
)
from ..base.exceptions import (
    UserNotParticipantError,
    PermissionDeniedError,
    ChatNotFoundError,
)
from src.modules.chats.reading.core.services.chat_reading_service import get_chat_reading_service
from src.modules.chats.participants import get_permission_service


group_chats_router = APIRouter(prefix="/api/group", tags=["group_chat"])


def get_use_cases() -> GroupUseCases:
    return GroupUseCases(
        group_protocol=get_group_chat_service(),
        permission_protocol=get_permission_service(),
        profile_protocol=get_profile_custom_service(),
        chat_reading_protocol=get_chat_reading_service(
            message_service=get_message_repository(),
        ),
    )


@group_chats_router.post(
    "/",
    response_model=GroupChatResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_group_chat(
        payload: CreateGroupChatRequest,
        current_user=Depends(get_current_user_depends()),
        use_cases: GroupUseCases = Depends(get_use_cases),
) -> GroupChatResponse:
    try:
        return await use_cases.create_chat(
            owner_uuid=current_user.uuid,
            title=payload.title,
            participant_uuids=payload.participant_uuids,
            permissions_map=payload.permissions_map,
        )
    except (GroupChatTitleRequiredError, InvalidGroupParticipantsError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create group chat: {str(e)}",
        )


@group_chats_router.get(
    "/",
    response_model=GetGroupChatsResponse,
)
async def get_group_chats(
        limit: int = Query(50, ge=1, le=100),
        offset: int = Query(0, ge=0),
        current_user=Depends(get_current_user_depends()),
        use_cases: GroupUseCases = Depends(get_use_cases),
) -> GetGroupChatsResponse:
    try:
        chats, total = await use_cases.get_user_group_chats(
            user_uuid=current_user.uuid,
            limit=limit,
            offset=offset,
        )
        return GetGroupChatsResponse(
            items=chats,
            total=total,
            limit=limit,
            offset=offset,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get group chats: {str(e)}",
        )


@group_chats_router.get(
    "/{chat_uuid}",
    response_model=GroupChatResponse,
)
async def get_group_chat(
        chat_uuid: str,
        current_user=Depends(get_current_user_depends()),
        use_cases: GroupUseCases = Depends(get_use_cases),
) -> GroupChatResponse:
    try:
        return await use_cases.get_chat(chat_uuid, current_user.uuid)
    except ChatNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except UserNotParticipantError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get group chat: {str(e)}",
        )


@group_chats_router.patch(
    "/{chat_uuid}",
    response_model=GroupChatResponse,
)
async def update_group_chat(
        chat_uuid: str,
        payload: UpdateGroupChatRequest,
        current_user=Depends(get_current_user_depends()),
        use_cases: GroupUseCases = Depends(get_use_cases),
) -> GroupChatResponse:
    try:
        return await use_cases.update_chat(
            chat_uuid=chat_uuid,
            actor_uuid=current_user.uuid,
            title=payload.title,
        )
    except ChatNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except (UserNotParticipantError, PermissionDeniedError) as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except GroupChatTitleRequiredError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update group chat: {str(e)}",
        )


@group_chats_router.delete(
    "/{chat_uuid}",
    response_model=DeleteGroupChatResponse,
)
async def delete_group_chat(
        chat_uuid: str,
        current_user=Depends(get_current_user_depends()),
        use_cases: GroupUseCases = Depends(get_use_cases),
) -> DeleteGroupChatResponse:
    try:
        result = await use_cases.delete_chat(chat_uuid, current_user.uuid)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Group chat {chat_uuid} not found",
            )
        return DeleteGroupChatResponse(message="Group chat deleted successfully")
    except ChatNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except (UserNotParticipantError, PermissionDeniedError) as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete group chat: {str(e)}",
        )


@group_chats_router.post(
    "/{chat_uuid}/participants",
    response_model=ParticipantActionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_group_participant(
        chat_uuid: str,
        payload: AddParticipantRequest,
        current_user=Depends(get_current_user_depends()),
        use_cases: GroupUseCases = Depends(get_use_cases),
) -> ParticipantActionResponse:
    try:
        await use_cases.add_participant(
            chat_uuid=chat_uuid,
            actor_uuid=current_user.uuid,
            user_uuid=payload.user_uuid,
            permissions=payload.permissions,
        )
        return ParticipantActionResponse(
            message="Participant added successfully",
            chat_uuid=chat_uuid,
            user_uuid=payload.user_uuid,
        )
    except ChatNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except (UserNotParticipantError, PermissionDeniedError) as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except ParticipantAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add participant: {str(e)}",
        )


@group_chats_router.delete(
    "/{chat_uuid}/participants/{user_uuid}",
    response_model=ParticipantActionResponse,
)
async def remove_group_participant(
        chat_uuid: str,
        user_uuid: str,
        current_user=Depends(get_current_user_depends()),
        use_cases: GroupUseCases = Depends(get_use_cases),
) -> ParticipantActionResponse:
    try:
        await use_cases.remove_participant(
            chat_uuid=chat_uuid,
            actor_uuid=current_user.uuid,
            user_uuid=user_uuid,
        )
        return ParticipantActionResponse(
            message="Participant removed successfully",
            chat_uuid=chat_uuid,
            user_uuid=user_uuid,
        )
    except ChatNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except (UserNotParticipantError, PermissionDeniedError) as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except ParticipantNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except CannotRemoveLastParticipantError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove participant: {str(e)}",
        )


@group_chats_router.put(
    "/{chat_uuid}/participants/{user_uuid}/permissions",
    response_model=ParticipantActionResponse,
)
async def update_group_participant_permissions(
        chat_uuid: str,
        user_uuid: str,
        payload: UpdateParticipantPermissionsRequest,
        current_user=Depends(get_current_user_depends()),
        use_cases: GroupUseCases = Depends(get_use_cases),
) -> ParticipantActionResponse:
    try:
        await use_cases.update_participant_permissions(
            chat_uuid=chat_uuid,
            actor_uuid=current_user.uuid,
            user_uuid=user_uuid,
            permissions=payload.permissions,
        )
        return ParticipantActionResponse(
            message="Participant permissions updated successfully",
            chat_uuid=chat_uuid,
            user_uuid=user_uuid,
        )
    except ChatNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except (UserNotParticipantError, PermissionDeniedError) as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except ParticipantNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update participant permissions: {str(e)}",
        )
