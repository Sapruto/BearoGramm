from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from fastapi import UploadFile

from src.modules.messages.extra_data.core.models.entities.message_data_entity import MessageDataEntity
from ..entities.message_reference_entity import MessageReferenceEntity


class SendMessageRequest(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    chat_uuid: str
    message_text: Optional[str] = Field(default=None)
    is_stated: Optional[bool] = Field(default=None)
    extra_data: Optional[MessageDataEntity] = Field(default=None)
    references: List[MessageReferenceEntity] = Field(default_factory=list)

    files: Optional[List[UploadFile]] = Field(default=None)


class UpdateMessageRequest(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    message_uuid: str
    message_text: Optional[str] = Field(default=None)
    extra_data: Optional[MessageDataEntity] = Field(default=None)
    clear_extra_data: bool = False

    to_add_files: Optional[List[UploadFile]] = Field(default=None)
    to_remove_file_uuids: Optional[List[str]] = Field(default=None)
