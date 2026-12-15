from typing import Optional

from src.core.settings import Settings
from src.core.logger import get_logger

from .client_interface import ClientInterface

logger = get_logger(__name__)


def _get_client() -> ClientInterface:
    from .client_test import ClientTest
    from .client_smtp import ClientSMTP

    if Settings.ENV == "test" or Settings.ENV == "development":
        return ClientTest()
    elif Settings.ENV == "production":
        return ClientSMTP()
    return ClientTest()


class ClientEmail:
    def __init__(self, email_client: Optional[ClientInterface] = None):
        self.email_client = email_client or _get_client()

    async def send_login(
        self,
        email: str,
        code: str,
        time_of_live_per_minutes: int,
        token: str = "",
    ) -> bool:
        return await self.email_client.send_login(
            email=email,
            code=code,
            time_of_live_per_minutes=time_of_live_per_minutes,
        )

    async def send_verify(
        self,
        email: str,
        code: str,
        time_of_live_per_minutes: int,
        token: str = "",
    ) -> bool:
        return await self.email_client.send_verify(
            email=email,
            code=code,
            time_of_live_per_minutes=time_of_live_per_minutes,
        )


def get_client_email_api() -> ClientEmail:
    return ClientEmail()
