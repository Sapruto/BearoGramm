from types import TracebackType
from typing import List, Optional

from .uow_mixin import UowMixin
from .uow_context import UowContext


class UnitOfWork:
    def __init__(self, *mixins: UowMixin):
        self.uow_context = UowContext(mixins=list(mixins))

    async def __aenter__(self) -> "UnitOfWork":
        for mixin in self.uow_context.mixins:
            await mixin.begin_uow()
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType],
    ) -> bool:
        if exc_type is not None:
            await self.rollback()
        else:
            await self.commit()

        for mixin in self.uow_context.mixins:
            await mixin.end_uow()

        self.uow_context = UowContext()

        return False

    async def rollback(self) -> None:
        for mixin in reversed(self.uow_context.mixins):
            await mixin.roll_back()

    async def commit(self) -> bool:
        for mixin in self.uow_context.mixins:
            success = await mixin.commit()
            if not success:
                await self.rollback()
                return False
        return True
