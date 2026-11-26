from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Form, File, UploadFile

from src.core.logger import get_logger
from src.modules.user.api.routers.login_required import get_current_user_depends

from ..core.exceptions import (
    ProfileCustomNotFoundError,
    ProfileCustomDataError, BadAvatarUrl,
    NotFoundProfile,
)
from ..core.services.profile_custom_service import (
    ProfileCustomService,
    get_profile_custom_service,
)
from ..models.dto.profile_custom_requests import (
    UpdateProfileRequest,
)
from ..models.dto.profile_custom_responses import (
    GetProfileResponse,
    UpdateProfileResponse,
)
from ..models.enums import Gender

logger = get_logger(__name__)

profile_custom_router = APIRouter(
    prefix="/api/profile", tags=["profile"]
)


async def get_update_profile_request(
    name: Optional[str] = Form(None),
    avatar_media: Optional[UploadFile] = File(None),
    banner_color: Optional[str] = Form(None),
    gender: Optional[Gender] = Form(None),
    bio: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    username: Optional[str] = Form(None),
) -> UpdateProfileRequest:
    return UpdateProfileRequest(
        name=name,
        avatar_media=avatar_media,
        banner_color=banner_color,
        gender=gender,
        bio=bio,
        email=email,
        username=username,
    )


@profile_custom_router.get("/me", response_model=GetProfileResponse)
async def me(
    current_user=Depends(get_current_user_depends()),
    service: ProfileCustomService = Depends(get_profile_custom_service),
) -> GetProfileResponse:
    try:
        return await service.get_me_profile_response(user_uuid=current_user.uuid)
    except NotFoundProfile:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not found profile")
    except Exception:
        logger.exception("Failed to get my profile")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get profile",
        )


@profile_custom_router.patch("/me", response_model=UpdateProfileResponse)
async def update_me(
    request: UpdateProfileRequest = Depends(get_update_profile_request),
    current_user=Depends(get_current_user_depends()),
    service: ProfileCustomService = Depends(get_profile_custom_service),
) -> UpdateProfileResponse:
    try:
        profile = await service.update_by_user(
            user_uuid=current_user.uuid,
            request=request,
        )
        return UpdateProfileResponse(
            success=True,
            message="Profile updated successfully",
            profile=profile,
        )
    except ProfileCustomNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ProfileCustomDataError, BadAvatarUrl) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception:
        logger.exception("Failed to update profile")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile",
        )


@profile_custom_router.get("/{profile_uuid}", response_model=GetProfileResponse)
async def get_profile(
    profile_uuid: str,
    current_user=Depends(get_current_user_depends()),
    service: ProfileCustomService = Depends(get_profile_custom_service),
) -> GetProfileResponse:
    try:
        profile = await service.get(profile_uuid=profile_uuid)
        if not profile:
            return GetProfileResponse(success=False)
        return GetProfileResponse(success=True, profile=profile)
    except Exception:
        logger.exception("Failed to get profile")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get profile",
        )


@profile_custom_router.get(
    "/user/{user_uuid}", response_model=GetProfileResponse
)
async def get_profile_by_user(
    user_uuid: str,
    current_user=Depends(get_current_user_depends()),
    service: ProfileCustomService = Depends(get_profile_custom_service),
) -> GetProfileResponse:
    try:
        response = await service.get_me_profile_response(user_uuid=user_uuid)
        if not response:
            return GetProfileResponse(success=False)
        return response
    except Exception:
        logger.exception("Failed to get profile by user")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get profile",
        )
