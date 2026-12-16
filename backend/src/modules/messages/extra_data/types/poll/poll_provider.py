from typing import Any, Dict, Optional

from .poll_creator import PollCreator
from .poll_data import PollExtraData
from ...core.base.extra_data_provider import ExtraDataProvider
from ...core.models.enums.extra_data_type import ExtraDataType


class PollProvider(ExtraDataProvider[PollExtraData, PollCreator]):
    def get_extra_data_type(self) -> ExtraDataType:
        return ExtraDataType.POLL

    async def from_creator(self, creator: PollCreator) -> PollExtraData:
        return PollExtraData(
            question=creator.question,
            options=list(creator.options),
            multi=creator.multi,
            anonymous=creator.anonymous,
        )

    async def prepare_to_public(
            self, entity: PollExtraData, viewer_uuid: Optional[str] = None
    ) -> Dict[str, Any]:
        data = entity.model_dump(mode="json")

        if not entity.anonymous:
            return data

        counts = [0] * len(entity.options)
        for user_votes in entity.votes.values():
            for idx in user_votes:
                if 0 <= idx < len(counts):
                    counts[idx] += 1

        public_votes: Dict[str, Any] = {}
        for i in range(len(entity.options)):
            my_vote = bool(viewer_uuid and i in entity.votes.get(viewer_uuid, []))
            public_votes[str(i)] = {"count": counts[i], "voted": my_vote}

        data["votes"] = public_votes
        data["votes_hidden"] = True
        return data

    async def prepare_to_private(self, entity: PollExtraData) -> Dict[str, Any]:
        return entity.model_dump(mode="json")

    async def from_private(self, raw: Dict[str, Any]) -> PollExtraData:
        return PollExtraData.model_validate(raw)
