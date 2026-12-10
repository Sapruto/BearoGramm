from typing import runtime_checkable, Protocol, Any


@runtime_checkable
class UowProtocol(Protocol):
    @property
    def session(self) -> Any:
        pass

    async def begin_uow(self, session: Any = None) -> None:
        pass

    async def commit(self) -> bool:
        pass

    async def roll_back(self) -> None:
        pass

    async def end_uow(self) -> None:
        pass
