from pydantic import BaseModel
from ..entities.chat_custom_entity import ChatCustomEntity


class UpdateChatCustomResponse(BaseModel):
    entity: ChatCustomEntity
