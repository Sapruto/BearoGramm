from typing import Annotated, Union

from pydantic import Field

from ...types.poll.poll_data import PollExtraData
from ...types.poll.poll_creator import PollCreator
from ...types.inline.inline_data import InlineKeyboardExtraData
from ...types.inline.inline_creator import InlineKeyboardCreator
from ...types.embed.embed_data import EmbedExtraData
from ...types.embed.embed_creator import EmbedCreator
from ...types.media.media_data import MediaExtraData
from ...types.media.media_creator import MediaCreator

ExtraDataUnion = Annotated[
    Union[
        PollExtraData,
        InlineKeyboardExtraData,
        EmbedExtraData,
        MediaExtraData,
    ],
    Field(discriminator="extra_data_type"),
]

ExtraDataCreatorUnion = Annotated[
    Union[
        PollCreator,
        InlineKeyboardCreator,
        EmbedCreator,
        MediaCreator,
    ],
    Field(discriminator="extra_data_type"),
]
