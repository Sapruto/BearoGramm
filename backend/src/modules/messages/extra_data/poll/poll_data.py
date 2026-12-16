from typing import Literal, List, Dict, Any

from pydantic import Field, field_serializer

from src.modules.messages.extra_data.base import BaseExtraData
from src.modules.messages.extra_data.extra_data_type import ExtraDataType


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

    @field_serializer("votes", when_used="json")
    def _hide_voters(self, votes: Dict[str, List[str]], _info) -> Dict[str, Any]:
        if not self.anonymous:
            return votes
        return {str(k): len(v) for k, v in votes.items()}
