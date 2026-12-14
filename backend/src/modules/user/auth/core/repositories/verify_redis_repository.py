from datetime import datetime, timedelta, timezone
from enum import Enum
import hashlib
import json
import secrets
from typing import Any, Mapping, Optional

from pydantic import BaseModel

from src.core.logger import get_logger
from src.core.redis import get_redis
from src.general.repository.redis.redis_base_mapper import BaseRedisMapper
from src.general.repository.redis.redis_base_repository import BaseRedisRepository

from ..base.base_auth import BaseAuth
from ..models.enums.auth_type import AuthType

logger = get_logger(__name__)


class VerifyEntity(BaseModel):
    auth_type: AuthType
    identifier: str
    payload: dict[str, Any]
    expired_at: datetime

    @property
    def is_expired(self) -> bool:
        now = datetime.now(timezone.utc)
        exp = (
            self.expired_at.replace(tzinfo=timezone.utc)
            if self.expired_at.tzinfo is None
            else self.expired_at
        )
        return now >= exp


class VerifyFields(str, Enum):
    AUTH_TYPE = "auth_type"
    IDENTIFIER = "identifier"
    PAYLOAD = "payload"
    EXPIRED_AT = "expired_at"


class VerifyMapper(BaseRedisMapper[VerifyEntity, VerifyFields]):
    key_prefix = "verify"
    storage_type = "hash"

    field_mapping: dict[VerifyFields, str] = {
        VerifyFields.AUTH_TYPE: "auth_type",
        VerifyFields.IDENTIFIER: "identifier",
        VerifyFields.PAYLOAD: "payload",
        VerifyFields.EXPIRED_AT: "expired_at",
    }

    @staticmethod
    def build_entity_id(auth_type: AuthType, identifier: str) -> str:
        normalized = identifier.strip().lower()
        hashed = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]
        return f"{auth_type.value}:{hashed}"

    async def to_redis(self, entity: VerifyEntity) -> dict[str, str]:
        return {
            "auth_type": entity.auth_type.value,
            "identifier": entity.identifier,
            "payload": json.dumps(entity.payload, ensure_ascii=False),
            "expired_at": entity.expired_at.isoformat(),
        }

    async def to_entity(self, data: dict[str, Any]) -> VerifyEntity:
        raw_auth_type = self._decode(data.get("auth_type"))
        raw_expired_at = self._decode(data.get("expired_at"))
        raw_payload = self._decode(data.get("payload"))

        return VerifyEntity(
            auth_type=AuthType(raw_auth_type),
            identifier=self._decode(data.get("identifier", "")),
            payload=json.loads(raw_payload) if raw_payload else {},
            expired_at=(
                datetime.fromisoformat(raw_expired_at)
                if raw_expired_at
                else datetime.now(timezone.utc)
            ),
        )

    async def to_redis_value(
        self, field: VerifyFields, value: Any
    ) -> tuple[str, Any]:
        redis_field = self.field_mapping.get(field, field.value)
        if value is None:
            return redis_field, ""
        if field == VerifyFields.AUTH_TYPE and isinstance(value, AuthType):
            return redis_field, value.value
        if field == VerifyFields.PAYLOAD and isinstance(value, Mapping):
            return redis_field, json.dumps(dict(value), ensure_ascii=False)
        if field == VerifyFields.EXPIRED_AT and isinstance(value, datetime):
            return redis_field, value.isoformat()
        return redis_field, str(value)

    async def to_entity_value(
        self, redis_field: str, value: Any
    ) -> tuple[VerifyFields, Any]:
        entity_field = self.reverse_field_mapping.get(redis_field)
        if entity_field is None:
            raise ValueError(f"No mapping found for Redis field: {redis_field}")
        if value is None:
            return entity_field, None

        decoded = self._decode(value)

        if entity_field == VerifyFields.AUTH_TYPE:
            return entity_field, AuthType(decoded)

        if entity_field == VerifyFields.PAYLOAD:
            try:
                return entity_field, json.loads(decoded) if decoded else {}
            except json.JSONDecodeError:
                logger.warning("Invalid payload JSON in Redis: %s", decoded)
                return entity_field, {}

        if entity_field == VerifyFields.EXPIRED_AT:
            try:
                return entity_field, datetime.fromisoformat(decoded)
            except ValueError:
                logger.warning("Invalid expired_at format in Redis: %s", decoded)
                return entity_field, None

        return entity_field, decoded

    async def to_redis_field(self, field: VerifyFields) -> str:
        return self.field_mapping.get(field, field.value)

    async def to_entity_field(self, redis_field: str) -> VerifyFields:
        entity_field = self.reverse_field_mapping.get(redis_field)
        if entity_field is None:
            raise ValueError(f"No mapping found for Redis field: {redis_field}")
        return entity_field

    def get_id_from_entity(self, entity: VerifyEntity) -> str:
        return self.build_entity_id(entity.auth_type, entity.identifier)

    @staticmethod
    def _decode(value: Any) -> str:
        if isinstance(value, bytes):
            return value.decode("utf-8")
        return str(value) if value is not None else ""


class VerifyRepository(
    BaseRedisRepository[VerifyMapper, VerifyFields, VerifyEntity]
):
    def __init__(self, ttl: int = 300):
        super().__init__(get_redis(), VerifyMapper(), ttl)

    @property
    def ttl(self) -> int:
        return self.default_ttl or 300

    def _build_key(self, auth: BaseAuth) -> str:
        entity_id = self._mapper.build_entity_id(
            auth.auth_type, auth.get_identifier()
        )
        return self._get_key(entity_id)

    async def create_for_auth(
        self,
        auth: BaseAuth,
        payload: Optional[Mapping[str, Any]] = None,
        ttl: Optional[int] = None,
    ) -> VerifyEntity:
        effective_ttl = ttl if ttl is not None else self.ttl
        entity = VerifyEntity(
            auth_type=auth.auth_type,
            identifier=auth.get_identifier(),
            payload=dict(payload) if payload else {},
            expired_at=datetime.now(timezone.utc) + timedelta(seconds=effective_ttl),
        )
        await self.save(entity)
        if ttl is not None and ttl != self.default_ttl:
            await self._set_ttl(self._build_key(auth), ttl)
        return entity

    async def get_by_auth(self, auth: BaseAuth) -> Optional[VerifyEntity]:
        key = self._build_key(auth)
        entity = await self._get_by_key(key)
        if entity is None:
            return None
        if entity.is_expired:
            await self.redis.delete(key)
            return None
        return entity

    async def verify_by_auth(
        self,
        auth: BaseAuth,
        expected: Mapping[str, Any],
        consume: bool = True,
    ) -> bool:
        if not expected:
            return False

        entity = await self.get_by_auth(auth)
        if entity is None:
            return False

        for key, actual_val in expected.items():
            if key not in entity.payload:
                return False
            stored_val = entity.payload[key]
            if isinstance(stored_val, str) and isinstance(actual_val, str):
                if not secrets.compare_digest(stored_val, actual_val.strip()):
                    return False
            elif stored_val != actual_val:
                return False

        if consume:
            await self.delete_by_auth(auth)

        return True

    async def delete_by_auth(self, auth: BaseAuth) -> bool:
        deleted = await self.redis.delete(self._build_key(auth))
        return bool(deleted)


def get_verify_repository() -> VerifyRepository:
    return VerifyRepository()
