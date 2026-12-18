from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from src.modules.profiles_custom.models.dto.profile_custom_responses import GetProfileResponse
from src.modules.chats.participants import Permission
from ..chat_types import ChatType


class GroupParticipantResponse(BaseModel):
    user_uuid: str
    profile: Optional[GetProfileResponse] = None
    permissions: List[Permission] = Field(default_factory=list)
    joined_at: Optional[datetime] = None


class GroupChatResponse(BaseModel):
    uuid: str
    chat_type: str = ChatType.GROUP
    title: Optional[str] = None
    owner_uuid: Optional[str] = None
    participants: List[GroupParticipantResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class GroupChatPreview(BaseModel):
    uuid: str
    chat_type: str = ChatType.GROUP
    title: Optional[str] = None
    owner_uuid: Optional[str] = None
    participants_count: int = 0
    participants_preview: List[GroupParticipantResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime] = None
    unread_count: int = 0


class CreateGroupChatRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    participant_uuids: List[str] = Field(..., min_length=2)


class UpdateGroupChatRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)


class AddParticipantRequest(BaseModel):
    user_uuid: str


class RemoveParticipantRequest(BaseModel):
    user_uuid: str


class UpdateParticipantPermissionsRequest(BaseModel):
    permissions: List[Permission]


class GetGroupChatsResponse(BaseModel):
    items: List[GroupChatPreview]
    total: int
    limit: int
    offset: int


class DeleteGroupChatResponse(BaseModel):
    message: str


class ParticipantActionResponse(BaseModel):
    message: str
    chat_uuid: str
    user_uuid: str
