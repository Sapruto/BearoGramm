from typing import Optional, Protocol, List, Dict, Any

from src.general.repository.sql.repository_protocol import RepositoryProtocol
from src.general.repository.sql.sql_query import SqlQuery
from src.core.logger import get_logger
from src.general.uow.unit_of_work import UnitOfWork
from src.general.uow.uow_mixin import UowMixin
from src.general.uow.uow_protocol import UowProtocol
from src.modules.profiles_custom.models.entities.profile_custom_entity import (
    ProfileCustomEntity,
)
from src.modules.user.sessions import CreateSessionRequest

from .exceptions import (
    FailedToCreateUser,
    FailedToSendCode,
    InvalidOrExpiredCode,
    SessionCreationFailed,
    InvalidPhoneNumber,
)
from ..models.entities.setup_profile_entities import SetupProfileTokenEntity
from ..models.entities.user_entity import UserEntity, UserFields
from ..models.dto.requests import (
    SendCodeRequest,
    VerifyCodeRequest,
    CreateProfileRequest,
)
from ..models.dto.responses import VerifyCodeResponse, UserDTO
from ...profiles_custom.models.dto.profile_custom_requests import UpdateProfileRequest

logger = get_logger(__name__)


class ProfileProtocol(UowProtocol, Protocol):
    async def create(
        self,
        user_uuid: str,
        name: Optional[str] = None,
        avatar_uuid: Optional[str] = None,
    ) -> ProfileCustomEntity:
        pass

    async def update_by_user(
        self,
        user_uuid: str,
        request: UpdateProfileRequest
    ) -> ProfileCustomEntity:
        pass

    async def get_by_user_uuid(self, user_uuid: str) -> Optional[ProfileCustomEntity]:
        pass

    def get_repository(self) -> UowMixin:
        pass


class VerifyProtocol(Protocol):
    async def send_login_code(self, phone_number: str) -> Optional[str]:
        pass

    async def verify_code(self, phone_number: str, code: str) -> bool:
        pass

    async def delete_code(self, code: str) -> None:
        pass


class SetupProfileTokenProtocol(Protocol):
    async def create_token(
        self,
        user_identifier: str,
        extra_claims: Optional[Dict[str, Any]] = None,
    ) -> SetupProfileTokenEntity:
        pass

    async def verify_token(self, token: str) -> Optional[SetupProfileTokenEntity]:
        pass

    async def consume_token(self, token: str) -> Optional[SetupProfileTokenEntity]:
        pass


class SessionProtocol(Protocol):
    token: str


class SessionServiceProtocol(Protocol):
    async def create_session(
        self, request: CreateSessionRequest
    ) -> Optional[SessionProtocol]:
        pass


class AuthUseCases:
    def __init__(
        self,
        profile_protocol: ProfileProtocol,
        user_repository: RepositoryProtocol,
        verify_service: VerifyProtocol,
        session_service: SessionServiceProtocol,
        setup_profile_token: SetupProfileTokenProtocol,
    ):
        self._profile_protocol = profile_protocol
        self._user_repository = user_repository
        self._verify_service = verify_service
        self._session_service = session_service
        self._setup_profile_token = setup_profile_token

    async def send_code(self, data: SendCodeRequest) -> None:
        phone_number = data.phone_number.strip()
        if not phone_number:
            raise InvalidPhoneNumber(phone_number)

        user = await self._user_repository.get(
            SqlQuery[UserFields]().add_filter(
                field=UserFields.PHONE_NUMBER, value=phone_number
            )
        )

        code = await self._verify_service.send_login_code(phone_number=phone_number)
        if not code:
            user_uuid = str(user.uuid) if user else "None"
            raise FailedToSendCode(
                phone_number, user_uuid, "Verify service returned None"
            )

    async def verify_phone(self, data: VerifyCodeRequest) -> VerifyCodeResponse:
        phone_number = data.phone_number.strip()
        code = data.code.strip()

        if not phone_number:
            raise InvalidPhoneNumber(phone_number)
        if not code or not await self._verify_service.verify_code(phone_number, code):
            raise InvalidOrExpiredCode(phone_number)

        user = await self._user_repository.get(
            SqlQuery[UserFields]().add_filter(
                field=UserFields.PHONE_NUMBER, value=phone_number
            )
        )
        if not user:
            token_to_profile_setup = await self._setup_profile_token.create_token(data.phone_number)
            token = token_to_profile_setup.token

            return VerifyCodeResponse(
                requires_profile_setup=True,
                token_to_profile_setup=token,
            )

        session = await self._session_service.create_session(
            CreateSessionRequest(user_uuid=str(user.uuid))
        )
        if not session:
            raise SessionCreationFailed(
                str(user.uuid), "Session service returned None"
            )

        await self._verify_service.delete_code(code)

        return VerifyCodeResponse(
            user_dto=UserDTO(token=session.token, user=user),
            requires_profile_setup=False,
        )

    async def create_profile(
        self, data: CreateProfileRequest, profile_data: UpdateProfileRequest
    ) -> UserDTO:
        token = data.token.strip()

        if not token:
            raise InvalidOrExpiredCode()

        setup_profile = await self._setup_profile_token.consume_token(token)
        if not setup_profile:
            raise InvalidOrExpiredCode()

        phone_number = setup_profile.user_identifier #TODO пока это телефон потому будет любой идентификатор

        mixins: List[UowMixin] = [self._user_repository, self._profile_protocol.get_repository()]
        async with UnitOfWork(*mixins):
            existing = await self._user_repository.get(
                SqlQuery[UserFields]().add_filter(
                    field=UserFields.PHONE_NUMBER, value=phone_number
                )
            )
            if existing:
                raise FailedToCreateUser(phone_number, "User already exists")

            user = await self._user_repository.save(
                UserEntity(phone_number=phone_number, username=data.username)
            )
            if not user:
                raise FailedToCreateUser(phone_number, "Repository returned None")

            await self._profile_protocol.create(user.uuid)
            await self._profile_protocol.update_by_user(user.uuid, profile_data)

        session = await self._session_service.create_session(
            CreateSessionRequest(user_uuid=user.uuid)
        )
        if not session:
            raise SessionCreationFailed(
                str(user.uuid), "Session service returned None"
            )

        return UserDTO(
            token=session.token,
            user=user,
        )
