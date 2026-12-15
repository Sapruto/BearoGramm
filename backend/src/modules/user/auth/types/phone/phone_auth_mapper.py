from typing import Any, Dict, Optional
import hashlib

from src.core.logger import get_logger
from src.core.settings import Settings
from src.general.security.encyptions.encrypter import Encrypter, get_encrypter

from ...core.models.enums.auth_type import AuthType
from ...core.base.base_auth_mapper import BaseAuthMapper
from .phone_auth_model import PhoneAuthModel

logger = get_logger(__name__)


class PhoneAuthMapper(BaseAuthMapper[PhoneAuthModel]):
    auth_type = AuthType.PHONE

    PHONE_KEY = "phone"
    PHONE_HASH_KEY = "phone_hash"
    PHONE_MASK_KEY = "phone_mask"

    def __init__(self, encrypter: Optional[Encrypter] = None):
        self.encrypter = encrypter or get_encrypter()
        self.hash_salt = Settings.PHONE.HASH_SALT

    def _normalize_phone(self, phone: str) -> str:
        cleaned = "".join(filter(str.isdigit, phone))
        if cleaned.startswith("8"):
            cleaned = "7" + cleaned[1:]
        if not cleaned.startswith("7"):
            cleaned = "7" + cleaned
        return f"+{cleaned}"

    def _hash_phone(self, phone: str) -> str:
        normalized = self._normalize_phone(phone)
        return hashlib.sha256(
            f"{self.hash_salt}:{normalized}".encode("utf-8")
        ).hexdigest()

    def _mask_phone(self, phone: str) -> str:
        normalized = self._normalize_phone(phone)
        if len(normalized) >= 11:
            return f"{normalized[:2]}***{normalized[-4:]}"
        return phone

    def get_type(self) -> AuthType:
        return AuthType.PHONE

    async def to_entity(self, orm: Dict[str, Any]) -> PhoneAuthModel:
        encrypted = orm.get(self.PHONE_KEY)
        phone_number = ""
        if encrypted:
            try:
                phone_number = await self.encrypter.decrypt_field(encrypted)
            except Exception as e:
                logger.error(f"Failed to decrypt phone: {e}")
                phone_number = ""
        return PhoneAuthModel(
            auth_type=self.auth_type,
            phone_number=phone_number,
        )

    async def to_orm(self, entity: PhoneAuthModel) -> Dict[str, Any]:
        if not entity.phone_number:
            return {
                "auth_type": self.auth_type.value,
                self.PHONE_KEY: None,
                self.PHONE_HASH_KEY: None,
                self.PHONE_MASK_KEY: None,
            }

        encrypted = await self.encrypter.encrypt_field(entity.phone_number)
        return {
            "auth_type": self.auth_type.value,
            self.PHONE_KEY: encrypted,
            self.PHONE_HASH_KEY: self._hash_phone(entity.phone_number),
            self.PHONE_MASK_KEY: self._mask_phone(entity.phone_number),
        }

    async def to_entity_identifier(self, orm_identifier: Any) -> Any:
        return await self.encrypter.decrypt_field(orm_identifier)

    async def to_orm_identifier(self, entity_identifier: Any) -> Any:
        return await self.encrypter.encrypt_field(entity_identifier)
