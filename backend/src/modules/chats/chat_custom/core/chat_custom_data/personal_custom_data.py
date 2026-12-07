from typing import Literal

from .base_custom_data import BaseChatCustomData
from .chat_custom_types import ChatCustomType


class PersonalCustomData(BaseChatCustomData):
    data_type: Literal[ChatCustomType.PERSONAL] = ChatCustomType.PERSONAL
