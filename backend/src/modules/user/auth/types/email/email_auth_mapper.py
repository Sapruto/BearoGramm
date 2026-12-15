from typing import Any, Dict, Optional
import hashlib

from src.core.logger import get_logger
from src.core.settings import Settings
from src.general.security.encyptions.encrypter import Encrypter, get_encrypter

from ...core.models.enums.auth_type import AuthType
from ...core.base.base_auth_mapper import BaseAuthMapper
from .email_auth_model import EmailAuthModel

logger = get_logger(__name__)


class EmailAuthMapper(BaseAuthMapper[EmailAuthModel]):
    auth_type = AuthType.EMAIL

    EMAIL_KEY = "email"
    EMAIL_HASH_KEY = "email_hash"
    EMAIL_MASK_KEY = "email_mask"

    def __init__(self, encrypter: Optional[Encrypter] = None):
        self.encrypter = encrypter or get_encrypter()
        self.hash_salt = Settings.EMAIL.HASH_SALT

    def _normalize_email(self, email: str) -> str:
        return email.strip().lower()

    def _hash_email(self, email: str) -> str:
        normalized = self._normalize_email(email)
        return hashlib.sha256(
            f"{self.hash_salt}:{normalized}".encode("utf-8")
        ).hexdigest()

    def _mask_email(self, email: str) -> str:
        normalized = self._normalize_email(email)
        if "@" not in normalized:
            return email
        local, domain = normalized.split("@", 1)
        if len(local) <= 2:
            masked_local = "*" * len(local)
        else:
            masked_local = f"{local[0]}***{local[-1]}"
        return f"{masked_local}@{domain}"

    def get_type(self) -> AuthType:
        return AuthType.EMAIL

    async def to_entity(self, orm: Dict[str, Any]) -> EmailAuthModel:
        encrypted = orm.get(self.EMAIL_KEY)
        email = ""
        if encrypted:
            try:
                email = await self.encrypter.decrypt_field(encrypted)
            except Exception as e:
                logger.error(f"Failed to decrypt email: {e}")
                email = ""
        return EmailAuthModel(
            auth_type=self.auth_type,
            email=email,
        )

    async def to_orm(self, entity: EmailAuthModel) -> Dict[str, Any]:
        if not entity.email:
            return {
                "auth_type": self.auth_type.value,
                self.EMAIL_KEY: None,
                self.EMAIL_HASH_KEY: None,
                self.EMAIL_MASK_KEY: None,
            }

        encrypted = await self.encrypter.encrypt_field(entity.email)
        return {
            "auth_type": self.auth_type.value,
            self.EMAIL_KEY: encrypted,
            self.EMAIL_HASH_KEY: self._hash_email(entity.email),
            self.EMAIL_MASK_KEY: self._mask_email(entity.email),
        }

    async def to_entity_identifier(self, orm_identifier: Any) -> Any:
        return await self.encrypter.decrypt_field(orm_identifier)

    async def to_orm_identifier(self, entity_identifier: Any) -> Any:
        return await self.encrypter.encrypt_field(entity_identifier)
