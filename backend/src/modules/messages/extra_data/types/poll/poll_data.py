from typing import Dict, List, Literal

from pydantic import Field

from ...core.base.extra_data import BaseExtraData
from ...core.models.enums.extra_data_type import ExtraDataType


class PollExtraData(BaseExtraData):
    extra_data_type: Literal[ExtraDataType.POLL] = ExtraDataType.POLL
    question: str
    options: List[str]
    multi: bool = Field(default=False)
    anonymous: bool = Field(default=True)
    votes: Dict[str, List[int]] = Field(default_factory=dict)

    @classmethod
    def sensitive_fields(cls) -> List[str]:
        return ["question", "options"]
