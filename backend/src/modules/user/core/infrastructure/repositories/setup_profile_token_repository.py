import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
from uuid import uuid4

from redis.asyncio import Redis

from src.core.redis import get_redis
from src.general.security.jwt.token_service import TokenService, get_token_service
from src.general.repository.redis.redis_base_mapper import BaseRedisMapper
from src.general.repository.redis.redis_base_repository import BaseRedisRepository

from src.modules.user.core.models.entities.setup_profile_entities import (
    SetupProfileTokenEntity,
    SetupProfileTokenFields,
)


class SetupProfileTokenRedisMapper(
    BaseRedisMapper[SetupProfileTokenEntity, SetupProfileTokenFields]
):
    key_prefix = "auth:setup_profile_token"
    storage_type = "hash"

    field_mapping: Dict[SetupProfileTokenFields, str] = {
        SetupProfileTokenFields.JTI: "jti",
        SetupProfileTokenFields.USER_IDENTIFIER: "user_identifier",
        SetupProfileTokenFields.TOKEN: "token",
        SetupProfileTokenFields.EXPIRES_AT: "expires_at",
        SetupProfileTokenFields.USED: "used",
        SetupProfileTokenFields.EXTRA_CLAIMS: "extra_claims",
    }

    def get_id_field(self) -> Optional[SetupProfileTokenFields]:
        return SetupProfileTokenFields.JTI

    async def to_redis(self, entity: SetupProfileTokenEntity) -> Dict[str, Any]:
        return {
            "jti": self.serialize_value(entity.jti),
            "user_identifier": self.serialize_value(entity.user_identifier),
            "token": self.serialize_value(entity.token),
            "expires_at": self.serialize_value(entity.expires_at),
            "used": self.serialize_value(entity.used),
            "extra_claims": self.serialize_value(entity.extra_claims),
        }

    async def to_entity(self, data: Dict[str, Any]) -> SetupProfileTokenEntity:
        raw_claims = data.get("extra_claims", "{}")
        if isinstance(raw_claims, bytes):
            raw_claims = raw_claims.decode("utf-8")
        try:
            extra_claims = json.loads(raw_claims) if raw_claims else {}
        except (json.JSONDecodeError, TypeError):
            extra_claims = {}

        return SetupProfileTokenEntity(
            jti=self.deserialize_value(data.get("jti", ""), str),
            user_identifier=self.deserialize_value(
                data.get("user_identifier", ""), str
            ),
            token=self.deserialize_value(data.get("token", ""), str),
            expires_at=self.deserialize_value(data.get("expires_at", ""), str),
            used=bool(self.deserialize_value(data.get("used", "false"), bool)),
            extra_claims=extra_claims,
        )

    async def to_redis_value(
        self, field: SetupProfileTokenFields, value: Any
    ) -> Tuple[str, Any]:
        redis_field = await self.to_redis_field(field)
        return redis_field, self.serialize_value(value)

    async def to_entity_value(
        self, redis_field: str, value: Any
    ) -> Tuple[SetupProfileTokenFields, Any]:
        entity_field = await self.to_entity_field(redis_field)
        if entity_field == SetupProfileTokenFields.USED:
            return entity_field, self.deserialize_value(value, bool)
        if entity_field == SetupProfileTokenFields.EXTRA_CLAIMS:
            return entity_field, self.deserialize_value(value, dict)
        return entity_field, self.deserialize_value(value, str)

    async def to_redis_field(self, field: SetupProfileTokenFields) -> str:
        if field not in self.field_mapping:
            raise ValueError(f"Unknown field: {field}")
        return self.field_mapping[field]

    async def to_entity_field(self, redis_field: str) -> SetupProfileTokenFields:
        if redis_field not in self.reverse_field_mapping:
            raise ValueError(f"Unknown redis field: {redis_field}")
        return self.reverse_field_mapping[redis_field]


class SetupProfileTokenRepository(
    BaseRedisRepository[
        SetupProfileTokenRedisMapper,
        SetupProfileTokenFields,
        SetupProfileTokenEntity,
    ]
):
    STAGE = "setup_profile"

    def __init__(
        self,
        redis_client: Redis,
        token_service: Optional[TokenService] = None,
        ttl: int = 900,
    ):
        super().__init__(
            redis_client=redis_client,
            mapper=SetupProfileTokenRedisMapper(),
            ttl=ttl,
        )
        self._token_service = token_service or get_token_service()

    async def create_token(
        self,
        user_identifier: str,
        extra_claims: Optional[Dict[str, Any]] = None,
    ) -> SetupProfileTokenEntity:
        normalized_identifier = str(user_identifier)
        expires_delta = timedelta(seconds=self.default_ttl or 900)
        expires_dt = datetime.now(timezone.utc) + expires_delta
        jti = str(uuid4())

        payload: Dict[str, Any] = {
            "sub": normalized_identifier,
            "jti": jti,
            "stage": self.STAGE,
        }
        if extra_claims:
            payload.update(extra_claims)

        encoded_jwt = self._token_service.create_access_token(
            data=payload,
            expires_delta=expires_delta,
        )

        entity = SetupProfileTokenEntity(
            jti=jti,
            user_identifier=normalized_identifier,
            token=encoded_jwt,
            expires_at=expires_dt.isoformat(),
            used=False,
            extra_claims=dict(extra_claims) if extra_claims else {},
        )
        return await self.save(entity)

    async def verify_token(self, token: str) -> Optional[SetupProfileTokenEntity]:
        payload = self._token_service.verify_token(token)
        if not payload or payload.get("stage") != self.STAGE:
            return None

        jti = payload.get("jti")
        sub = payload.get("sub")
        if not jti or not sub:
            return None

        entity = await self.get_by_id(jti)
        if (
            entity is None
            or entity.used
            or entity.token != token
            or entity.user_identifier != sub
        ):
            return None

        try:
            expires_at = datetime.fromisoformat(entity.expires_at)
        except ValueError:
            return None
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) >= expires_at:
            await self.delete_by_id(entity.jti)
            return None

        return entity

    async def consume_token(self, token: str) -> Optional[SetupProfileTokenEntity]:
        entity = await self.verify_token(token)
        if entity is None:
            return None

        await self.delete_by_id(entity.jti)
        entity.used = True
        return entity


def get_setup_profile_repository() -> SetupProfileTokenRepository:
    return SetupProfileTokenRepository(get_redis())
