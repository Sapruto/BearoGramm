from typing import List
from pydantic import BaseModel

from src.modules.messages.extra_data.core.models.enums.extra_data_type import ExtraDataType


class BaseExtraData(BaseModel):
    extra_data_type: ExtraDataType

    @classmethod
    def sensitive_fields(cls) -> List[str]:
        return []
