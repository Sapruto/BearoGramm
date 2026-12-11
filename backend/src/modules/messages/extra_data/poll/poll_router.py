from fastapi import APIRouter, Depends, HTTPException, status

from src.modules.chats.participants import NotParticipant
from src.modules.messages.api.message_router_names import MessageRoutes
from src.modules.user import get_current_user_depends, UserEntity

from .poll_dto import VoteRequest, VoteResponse
from .poll_service import (
    InvalidVote,
    PollAccessDenied,
    PollNotFound,
    PollService,
    VoteNotSaved,
    get_poll_service,
)

poll_router = APIRouter(prefix="/poll", tags=["polls"])


@poll_router.post("/vote/{message_uuid}", response_model=VoteResponse)
async def vote(
    message_uuid: str,
    request: VoteRequest,
    service: PollService = Depends(get_poll_service),
    current_user: UserEntity = Depends(get_current_user_depends()),
):
    try:
        return await service.vote(message_uuid, request, current_user.uuid)
    except PollNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Poll not found")
    except (NotParticipant, PollAccessDenied):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    except InvalidVote as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except VoteNotSaved:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Vote not saved")
