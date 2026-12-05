from pydantic import BaseModel


class UpdateChatCustomRequest(BaseModel):
    chat_uuid: str
