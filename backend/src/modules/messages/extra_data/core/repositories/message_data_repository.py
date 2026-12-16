from src.general.repository.sql.sql_base_repository import BaseRepository

from src.modules.messages.extra_data.core.repositories.message_data_mapper import MessageDataMapper
from src.modules.messages.extra_data.core.models.entities.message_data_entity import (
    MessageDataFields,
    MessageDataEntity,
)
from src.modules.messages.extra_data.core.models.orm.message_data_orm import MessageDataORM


class MessageDataRepository(
    BaseRepository[MessageDataFields, MessageDataEntity, MessageDataORM]
):
    def __init__(self):
        mapper = MessageDataMapper()
        super().__init__(
            mapper=mapper,
            model=MessageDataORM,
            identifier_field=MessageDataORM.message_uuid,
            immutable_fields=[
                MessageDataORM.message_uuid,
            ],
        )


def get_message_data_repository() -> MessageDataRepository:
    return MessageDataRepository()
