from ..base.exceptions import ChatError


class GroupChatError(ChatError):
    pass


class GroupChatNotFoundError(GroupChatError):
    def __init__(self, chat_uuid: str):
        self.chat_uuid = chat_uuid
        super().__init__(f"Group chat {chat_uuid} not found")


class InvalidGroupParticipantsError(GroupChatError):
    def __init__(self, message: str = "Group chat must have at least 2 participants"):
        super().__init__(message)


class ParticipantAlreadyExistsError(GroupChatError):
    def __init__(self, user_uuid: str, chat_uuid: str):
        self.user_uuid = user_uuid
        self.chat_uuid = chat_uuid
        super().__init__(f"User {user_uuid} is already a participant of chat {chat_uuid}")


class ParticipantNotFoundError(GroupChatError):
    def __init__(self, user_uuid: str, chat_uuid: str):
        self.user_uuid = user_uuid
        self.chat_uuid = chat_uuid
        super().__init__(f"User {user_uuid} is not a participant of chat {chat_uuid}")


class CannotRemoveLastParticipantError(GroupChatError):
    def __init__(self):
        super().__init__("Cannot remove the last participant from a group chat")


class GroupChatTitleRequiredError(GroupChatError):
    def __init__(self):
        super().__init__("Group chat title is required")
