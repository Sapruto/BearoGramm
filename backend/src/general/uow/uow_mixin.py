from abc import ABC, abstractmethod


class UowMixin(ABC):
    @abstractmethod
    async def begin_uow(self) -> None:
        pass

    @abstractmethod
    async def end_uow(self) -> None:
        pass

    @abstractmethod
    async def roll_back(self) -> None:
        pass

    @abstractmethod
    async def commit(self) -> bool:
        pass
