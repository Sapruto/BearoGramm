from typing import List

from src.general.repository.sql.sql_query import SqlQuery
from src.modules.chats.participants import (
    get_permission_service,
    MessageAction,
    ResourceType,
)
from src.modules.messages.extra_data.core.repositories.message_data_repository import (
    get_message_data_repository,
)
from src.modules.messages.core.repositories.message_repository import get_message_repository
from src.modules.messages.extra_data.core.models.entities.message_data_entity import MessageDataFields
from src.modules.messages.extra_data.core.models.enums.extra_data_type import ExtraDataType

from .poll_data import PollExtraData
from .poll_dto import VoteRequest, VoteResponse
from src.modules.messages.core.services.notify_message_event import get_notificator_message_event, MessageEventType


class PollNotFound(Exception):
    pass


class PollAccessDenied(Exception):
    pass


class InvalidVote(Exception):
    pass


class VoteNotSaved(Exception):
    pass


class PollService:
    def __init__(self):
        self._message_repository = get_message_repository()
        self._message_data_repository = get_message_data_repository()
        self._permission_service = get_permission_service()
        self._notifier = get_notificator_message_event()

    @staticmethod
    def _validate_vote(poll: PollExtraData, chosen: List[int]) -> None:
        if any(i < 0 or i >= len(poll.options) for i in chosen):
            raise InvalidVote("Unknown option")
        if not poll.multi and len(chosen) > 1:
            raise InvalidVote("Only one option allowed")

    async def vote(
        self, message_uuid: str, request: VoteRequest, user_uuid: str
    ) -> VoteResponse:
        message = await self._message_repository.get_by_uuid(message_uuid)
        if not message:
            raise PollNotFound()

        allowed = await self._permission_service.validate(
            user_uuid, message.chat_uuid, ResourceType.CHAT, MessageAction.GET
        )
        if not allowed:
            raise PollAccessDenied()

        data = await self._message_data_repository.get(
            SqlQuery[MessageDataFields]().add_filter(MessageDataFields.MESSAGE_UUID, message_uuid)
        )
        if not data or data.extra_data_type != ExtraDataType.POLL:
            raise PollNotFound()

        poll: PollExtraData = data.payload
        chosen = sorted(set(request.option_indexes))
        self._validate_vote(poll, chosen)

        votes = dict(poll.votes)
        if chosen:
            votes[user_uuid] = chosen
        else:
            votes.pop(user_uuid, None)
        poll.votes = votes

        new_message_data = await self._message_data_repository.save(data)
        if not new_message_data:
            raise VoteNotSaved()

        await self._notifier.notify_about_message_event_by_uuid(new_message_data.message_uuid, MessageEventType.EXTRA_DATA_UPDATE)

        return VoteResponse(
            results=[
                sum(i in user_votes for user_votes in votes.values())
                for i in range(len(poll.options))
            ],
            total_voters=len(votes),
            my_vote=chosen,
        )


def get_poll_service() -> PollService:
    return PollService()
