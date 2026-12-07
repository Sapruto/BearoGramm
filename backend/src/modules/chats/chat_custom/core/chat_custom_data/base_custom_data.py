from pydantic import BaseModel

from .chat_custom_types import ChatCustomType


class BaseChatCustomData(BaseModel):
    data_type: ChatCustomType
