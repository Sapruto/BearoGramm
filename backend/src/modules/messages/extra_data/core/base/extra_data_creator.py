from pydantic import BaseModel

from src.modules.messages.extra_data.core.models.enums.extra_data_type import ExtraDataType


class BaseExtraDataCreator(BaseModel):
    extra_data_type: ExtraDataType
