from abc import ABC, abstractmethod


class ClientInterface(ABC):
    @abstractmethod
    async def send_login(
        self,
        email: str,
        code: str,
        time_of_live_per_minutes: int,
    ) -> bool:
        pass

    @abstractmethod
    async def send_verify(
        self,
        email: str,
        code: str,
        time_of_live_per_minutes: int,
    ) -> bool:
        pass
