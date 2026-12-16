from typing import List, Literal

from pydantic import Field

from ...core.base.extra_data_creator import BaseExtraDataCreator
from ...core.models.enums.extra_data_type import ExtraDataType


class PollCreator(BaseExtraDataCreator):
    extra_data_type: Literal[ExtraDataType.POLL] = ExtraDataType.POLL
    question: str
    options: List[str]
    multi: bool = Field(default=False)
    anonymous: bool = Field(default=True)
