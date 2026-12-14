from typing import Optional

from src.core.logger import get_logger

from ...core.base.base_auth_service import BaseAuthService, PurposeType
from ...core.models.enums.auth_type import AuthType
from ...core.repositories.verify_redis_repository import (
    VerifyEntity,
    VerifyRepository,
    get_verify_repository,
)
from .clients.client_sms_api import ClientSMS, get_client_sms_api
from .phone_auth_creator import PhoneAuthCreator

logger = get_logger(__name__)


class PhoneService(BaseAuthService[PhoneAuthCreator, VerifyEntity]):
    def __init__(
        self,
        verify_repository: Optional[VerifyRepository] = None,
        sms_api: Optional[ClientSMS] = None,
    ):
        self.verify_repository = verify_repository or get_verify_repository()
        self.sms_api = sms_api or get_client_sms_api()

    def get_type(self) -> AuthType:
        return AuthType.PHONE

    async def initiate(self, model: PhoneAuthCreator, purpose: PurposeType) -> bool:
        auth = model.to_auth()
        try:
            payload = model.build_payload(purpose=purpose)
            await self.verify_repository.create_for_auth(auth=auth, payload=payload)

            ttl_minutes = self.verify_repository.ttl // 60
            code = payload["code"]

            if purpose == PurposeType.LOGIN:
                sent = await self.sms_api.send_login_code(
                    phone_number=auth.get_identifier(),
                    code=code,
                    time_of_live_per_minuts=ttl_minutes,
                )
            elif purpose == PurposeType.VERIFY:
                sent = await self.sms_api.send_verify_code(
                    phone_number=auth.get_identifier(),
                    code=code,
                    time_of_live_per_minuts=ttl_minutes,
                )
            else:
                raise ValueError(f"Unsupported purpose: {purpose}")

            if not sent:
                await self.verify_repository.delete_by_auth(auth)
                return False
            return True
        except Exception as e:
            logger.error(f"Error initiating {purpose}: {e}")
            await self.verify_repository.delete_by_auth(auth)
            return False

    async def complete(self, verify_data: VerifyEntity) -> bool:
        try:
            creator = PhoneAuthCreator(phone=verify_data.identifier)
            auth = creator.to_auth()
            expected = creator.build_expected(
                code=verify_data.payload.get("code", ""),
                purpose=verify_data.payload.get("purpose"),
            )
            return await self.verify_repository.verify_by_auth(
                auth=auth,
                expected=expected,
                consume=True,
            )
        except Exception as e:
            logger.error(f"Error completing phone auth: {e}")
            return False


def get_phone_service() -> PhoneService:
    return PhoneService()
