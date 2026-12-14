from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Form, UploadFile, File
from sqlalchemy.exc import IntegrityError
from starlette.requests import Request

from src.core.limiter import limiter
from src.core.logger import get_logger
from src.modules.profiles_custom.core.exceptions import ProfileCustomAlreadyExistsError, ProfileCustomDataError
from src.modules.profiles_custom.core.services.profile_custom_service import get_profile_custom_service
from src.modules.profiles_custom.models.dto.profile_custom_requests import UpdateProfileRequest
from src.modules.profiles_custom.models.enums import Gender
from src.modules.user.auth.core.registry.factory import get_global_registry
from src.modules.user.auth.core.repositories.auth_repository import get_auth_repository
from src.modules.user.core.infrastructure.exceptions import (
    FailedToCreateUser,
    FailedToSendCode,
    FailedToGetLoginToken,
    InvalidOrExpiredCode,
    UserNotFound,
    VerificationFailed,
    SessionCreationFailed,
    InvalidPhoneNumber, InvalidIdentifier
)
from src.modules.user.core.infrastructure.repositories.setup_profile_token_repository import \
    get_setup_profile_repository
from src.modules.user.core.infrastructure.repositories.user_repository import get_user_repository
from src.modules.user.core.infrastructure.use_cases import AuthUseCases
from src.modules.user.core.models.dto.requests import SendCodeRequest, VerifyCodeRequest, CreateProfileRequest
from src.modules.user.core.models.dto.responses import VerifyCodeResponse, UserDTO
from src.modules.user.sessions import get_session_service_api
from .auth_route_names import AuthRoutes

auth_router = APIRouter(prefix=AuthRoutes.base, tags=["auth"])
logger = get_logger()


def get_use_cases() -> AuthUseCases:
    return AuthUseCases(
        profile_protocol=get_profile_custom_service(),
        user_repository=get_user_repository(),
        auth_repository=get_auth_repository(),
        auth_registry=get_global_registry(),
        session_service=get_session_service_api(),
        setup_profile_token=get_setup_profile_repository(),
    )


@auth_router.post(
    AuthRoutes.send_code,
    status_code=status.HTTP_200_OK
)
@limiter.limit("10/10minutes")
async def send_code(
    request: Request,
    data: SendCodeRequest,
    use_cases: AuthUseCases = Depends(get_use_cases)
) -> None:
    try:
        return await use_cases.send_code(data.creator)
    except (InvalidPhoneNumber, InvalidIdentifier) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "INVALID_PHONE_NUMBER",
                "message": e.message,
                "details": e.details
            }
        )
    except FailedToCreateUser as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "FAILED_TO_CREATE_USER",
                "message": e.message,
                "details": e.details
            }
        )
    except FailedToSendCode as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "FAILED_TO_SEND_CODE",
                "message": e.message,
                "details": e.details
            }
        )
    except FailedToGetLoginToken as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "FAILED_TO_GET_LOGIN_TOKEN",
                "message": e.message,
                "details": e.details
            }
        )
    except Exception as e:
        logger.error(e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred"
            }
        )


@auth_router.post(
    AuthRoutes.verify_phone,
    response_model=VerifyCodeResponse,
    status_code=status.HTTP_200_OK
)
@limiter.limit("10/10minutes")
async def verify_code(
    request: Request,
    data: VerifyCodeRequest,
    use_cases: AuthUseCases = Depends(get_use_cases)
) -> VerifyCodeResponse:
    try:
        return await use_cases.verify(data.creator)
    except InvalidPhoneNumber as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "INVALID_PHONE_NUMBER",
                "message": e.message,
                "details": e.details
            }
        )
    except (InvalidOrExpiredCode, InvalidIdentifier) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "INVALID_OR_EXPIRED_CODE",
                "message": e.message,
                "details": e.details
            }
        )
    except UserNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "USER_NOT_FOUND",
                "message": e.message,
                "details": e.details
            }
        )
    except SessionCreationFailed as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "SESSION_CREATION_FAILED",
                "message": e.message,
                "details": e.details
            }
        )
    except VerificationFailed as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "VERIFICATION_FAILED",
                "message": e.message,
                "details": e.details
            }
        )
    except Exception as e:
        logger.error(e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred"
            }
        )


@auth_router.post(
    AuthRoutes.create_profile,
    status_code=status.HTTP_200_OK
)
@limiter.limit("10/10minutes")
async def create_profile(
    request: Request,
    data: CreateProfileRequest = Depends(CreateProfileRequest.as_form),
    name: str = Form(...),
    banner_color: Optional[str] = Form(default=None),
    gender: Optional[Gender] = Form(default=None),
    bio: Optional[str] = Form(default=None),
    avatar_media: Optional[UploadFile] = File(default=None),
    use_cases: AuthUseCases = Depends(get_use_cases),
) -> UserDTO:
    profile_data = UpdateProfileRequest(
        name=name,
        avatar_media=avatar_media,
        banner_color=banner_color,
        gender=gender,
        bio=bio,
    )
    try:
        return await use_cases.create_profile(data, profile_data)

    except InvalidPhoneNumber as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "INVALID_PHONE_NUMBER",
                "message": e.message,
                "details": e.details,
            },
        )
    except InvalidOrExpiredCode as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "INVALID_OR_EXPIRED_CODE",
                "message": e.message,
                "details": e.details,
            },
        )
    except (ProfileCustomAlreadyExistsError, ProfileCustomDataError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "PROFILE_CREATION_FAILED",
                "message": "Create profile request failed",
            },
        )

    except (FailedToCreateUser, IntegrityError) as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "FAILED_TO_CREATE_USER",
                "message": e.message,
                "details": e.details,
            },
        )

    except SessionCreationFailed as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "SESSION_CREATION_FAILED",
                "message": e.message,
                "details": e.details,
            },
        )

    except Exception as e:
        logger.error(f"Error in create_profile: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",

            },
        )
