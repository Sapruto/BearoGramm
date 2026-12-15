from typing import Optional

from src.core.logger import get_logger

from ...core.base.base_auth_service import BaseAuthService, PurposeType
from ...core.models.enums.auth_type import AuthType
from ...core.repositories.verify_redis_repository import (
    VerifyRepository,
    get_verify_repository,
)
from .clients.client_email_api import ClientEmail, get_client_email_api
from .email_auth_creator import EmailAuthCreator

logger = get_logger(__name__)


class EmailAuthService(BaseAuthService[EmailAuthCreator]):
    def __init__(
        self,
        verify_repository: Optional[VerifyRepository] = None,
        email_api: Optional[ClientEmail] = None,
    ):
        self.verify_repository = verify_repository or get_verify_repository()
        self.email_api = email_api or get_client_email_api()

    def get_type(self) -> AuthType:
        return AuthType.EMAIL

    async def initiate(self, model: EmailAuthCreator, purpose: PurposeType) -> bool:
        try:
            auth = model.to_auth()
            payload = model.build_payload(purpose=purpose.value)
            await self.verify_repository.create_for_auth(auth=auth, payload=payload)

            ttl_minutes = max(1, self.verify_repository.ttl // 60)
            code = payload["credential"]

            if purpose == PurposeType.LOGIN:
                sent = await self.email_api.send_login(
                    email=auth.get_identifier(),
                    code=code,
                    time_of_live_per_minutes=ttl_minutes,
                )
            elif purpose == PurposeType.VERIFY:
                sent = await self.email_api.send_verify(
                    email=auth.get_identifier(),
                    code=code,
                    time_of_live_per_minutes=ttl_minutes,
                )
            else:
                raise ValueError(f"Unsupported purpose: {purpose}")

            if not sent:
                await self.verify_repository.delete_by_auth(auth)
                return False
            return True
        except Exception as e:
            logger.error(e, exc_info=True)
            return False

    async def complete(self, model: EmailAuthCreator) -> bool:
        try:
            auth = model.to_auth()
            entity = await self.verify_repository.get_by_auth(auth)
            if entity is None:
                return False
            if not model.verify(entity.payload):
                return False
            await self.verify_repository.delete_by_auth(auth)
            return True
        except Exception as e:
            logger.error(f"Error completing email auth: {e}")
            return False


def get_email_service() -> EmailAuthService:
    return EmailAuthService()
