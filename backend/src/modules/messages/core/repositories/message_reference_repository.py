from typing import Optional

from src.general.repository.sql.sql_base_repository import BaseRepository

from .mappers.message_reference_mapper import MessageReferenceMapper
from ...models.entities.message_reference_entity import (
    MessageReferenceFields,
    MessageReferenceEntity,
)
from ...models.orm.message_reference_orm import MessageReferenceORM


class MessageReferenceRepository(
    BaseRepository[
        MessageReferenceFields, MessageReferenceEntity, MessageReferenceORM
    ]
):
    def __init__(self):
        mapper = MessageReferenceMapper()
        super().__init__(
            mapper=mapper,
            model=MessageReferenceORM,
            identifier_field=MessageReferenceORM.uuid,
            immutable_fields=[
                MessageReferenceORM.uuid,
                MessageReferenceORM.created_at,
                MessageReferenceORM.message_uuid,
            ],
        )


def get_message_reference_repository() -> MessageReferenceRepository:
    return MessageReferenceRepository()
