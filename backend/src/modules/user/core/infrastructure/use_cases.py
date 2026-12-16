from typing import Optional, Protocol, List, Dict, Any

from src.general.repository.sql.repository_protocol import RepositoryProtocol
from src.core.logger import get_logger
from src.general.repository.sql.sql_query import SqlQuery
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
    InvalidIdentifier,
)
from src.modules.user.core.models.entities.setup_profile_entities import SetupProfileTokenEntity
from src.modules.user.core.models.entities.user_entity import UserEntity, UserFields
from src.modules.user.core.models.dto.requests import CreateProfileRequest
from src.modules.profiles_custom.models.dto.profile_custom_requests import UpdateProfileRequest

from src.modules.user.auth.core.base.base_auth_creator import BaseAuthCreatorModel
from src.modules.user.auth.core.base.base_auth_service import PurposeType
from src.modules.user.auth.core.registry.auth_type_registry import AuthTypeRegistry
from src.modules.user.auth.core.registry.factory import AuthCreatorAdapter
from ..models.dto.responses import VerifyCodeResponse, UserDTO
from ...auth.core.models.entities.auth_entity import AuthEntity
from ...auth.core.models.enums.auth_type import AuthType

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


class AuthRepositoryProtocol(RepositoryProtocol):
    async def get_by_auth_type_and_identifier(
        self, auth_type: AuthType, identifier: str
    ) -> Optional[AuthEntity]:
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
        auth_repository: AuthRepositoryProtocol,
        auth_registry: AuthTypeRegistry,
        session_service: SessionServiceProtocol,
        setup_profile_token: SetupProfileTokenProtocol,
    ):
        self._profile_protocol = profile_protocol
        self._user_repository = user_repository
        self._auth_repository = auth_repository
        self._auth_registry = auth_registry
        self._session_service = session_service
        self._setup_profile_token = setup_profile_token

    async def send_code(self, creator: BaseAuthCreatorModel) -> None:
        identifier = creator.get_identifier().strip()
        if not identifier:
            raise InvalidIdentifier(identifier)

        service = self._auth_registry.get_service(creator.auth_type)
        if not await service.initiate(creator, purpose=PurposeType.LOGIN):
            raise FailedToSendCode(
                identifier, "None", "Auth service returned False"
            )

    async def verify(self, creator: BaseAuthCreatorModel) -> VerifyCodeResponse:
        identifier = creator.get_identifier().strip()
        if not identifier:
            raise InvalidIdentifier(identifier)

        service = self._auth_registry.get_service(creator.auth_type)
        if not await service.complete(creator):
            logger.warning(
                "verify: code rejected auth_type=%s identifier=%r",
                creator.auth_type, identifier,
            )
            raise InvalidOrExpiredCode(identifier)

        logger.info(
            "verify: lookup auth_type=%s (%s) identifier=%r raw_identifier=%r",
            creator.auth_type, type(creator.auth_type).__name__,
            identifier, creator.get_identifier(),
        )

        auth = await self._auth_repository.get_by_auth_type_and_identifier(
            creator.auth_type, identifier
        )
        logger.info(
            "verify: lookup result found=%s auth_user_uuid=%s",
            auth is not None, getattr(auth, "user_uuid", None),
        )

        if not auth:
            logger.warning(
                "verify: auth record NOT found -> requires_profile_setup=True "
                "auth_type=%s identifier=%r",
                creator.auth_type, identifier,
            )
            token = await self._setup_profile_token.create_token(
                identifier,
                extra_claims={"creator": creator.model_dump()},
            )
            logger.info("verify: setup token created for identifier=%r", identifier)
            return VerifyCodeResponse(
                requires_profile_setup=True,
                token_to_profile_setup=token.token,
            )

        user = await self._user_repository.get(SqlQuery[UserFields]().add_filter(field=UserFields.UUID, value=auth.user_uuid))
        if not user:
            logger.error(
                "verify: auth exists but user not found auth_user_uuid=%s",
                auth.user_uuid,
            )
            raise InvalidOrExpiredCode(identifier)

        session = await self._session_service.create_session(
            CreateSessionRequest(user_uuid=str(user.uuid))
        )
        if not session:
            logger.error("verify: session creation failed user_uuid=%s", user.uuid)
            raise SessionCreationFailed(
                str(user.uuid), "Session service returned None"
            )

        logger.info("verify: login ok user_uuid=%s", user.uuid)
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

        identifier = setup_profile.user_identifier
        claims = setup_profile.extra_claims or {}
        creator_data = claims.get("creator")
        if not creator_data:
            raise InvalidOrExpiredCode()

        creator = AuthCreatorAdapter.validate_python(creator_data)

        mixins: List[UowMixin] = [
            self._user_repository,
            self._auth_repository,
            self._profile_protocol.get_repository(),
        ]
        async with UnitOfWork(*mixins):
            existing = await self._auth_repository.get_by_auth_type_and_identifier(
                creator.auth_type, identifier
            )
            if existing:
                raise FailedToCreateUser(identifier, "User already exists")

            user = await self._user_repository.save(
                UserEntity(username=data.username)
            )
            if not user:
                raise FailedToCreateUser(identifier, "Repository returned None")

            auth_entity = AuthEntity(
                user_uuid=user.uuid,
                auth_type=creator.auth_type,
                identifier=creator.get_identifier(),
                auth_payload=creator.model_dump(),
                is_verified=True,
                schema_version=1,
            )
            await self._auth_repository.save(auth_entity)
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
