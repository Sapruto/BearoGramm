from pydantic import BaseModel, Field, ConfigDict
from typing import List
from .uow_mixin import UowMixin


class UowContext(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    mixins: List[UowMixin] = Field(default=[])
