from enum import Enum

from pydantic import BaseModel, Field, model_validator

from src.modules.messages.extra_data.core.factory.extra_data_union import ExtraDataUnion
from src.modules.messages.extra_data.core.models.enums.extra_data_type import ExtraDataType


class MessageDataFields(str, Enum):
    MESSAGE_UUID = "message_uuid"
    EXTRA_DATA_TYPE = "extra_data_type"
    PAYLOAD = "payload"
    SCHEMA_VERSION = "schema_version"

    def __str__(self):
        return self.value


class MessageDataEntity(BaseModel):
    message_uuid: str = Field(default="")
    extra_data_type: ExtraDataType
    payload: ExtraDataUnion
    schema_version: int = Field(default=1)

    @model_validator(mode="after")
    def _check_type_matches_payload(self) -> "MessageDataEntity":
        if self.payload.extra_data_type != self.extra_data_type:
            raise ValueError(
                f"extra_data_type={self.extra_data_type.value!r} "
                f"does not match payload.extra_data_type="
                f"{self.payload.extra_data_type.value!r}"
            )
        return self

    def with_message_uuid(self, uuid: str) -> "MessageDataEntity":
        self.message_uuid = uuid
        return self
