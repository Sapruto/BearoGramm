from src.core.logger import get_logger

from .client_interface import ClientInterface

logger = get_logger(__name__)


class ClientTest(ClientInterface):
    async def send_login(
        self,
        email: str,
        code: str,
        time_of_live_per_minutes: int,
    ) -> bool:
        logger.info(
            f"send_login_code email={email} code={code} "
            f"ttl={time_of_live_per_minutes}"
        )
        return True

    async def send_verify(
        self,
        email: str,
        code: str,
        time_of_live_per_minutes: int,
    ) -> bool:
        logger.info(
            f"send_verify_code email={email} code={code} "
            f"ttl={time_of_live_per_minutes}"
        )
        return True
