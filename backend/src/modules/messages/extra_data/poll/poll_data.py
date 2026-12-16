from typing import Literal, List, Dict, Any

from pydantic import Field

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

    def public_dict(self) -> Dict[str, Any]:
        data = self.model_dump(mode="json")
        if self.anonymous:
            data["votes"] = {str(k): len(v) for k, v in self.votes.items()}
            data["votes_hidden"] = True
        return data
