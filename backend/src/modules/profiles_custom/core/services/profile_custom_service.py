from asyncio import gather
from typing import Optional, Dict, List
from datetime import datetime, timezone

from src.core.logger import get_logger
from src.general.repository.sql.sql_query import SqlQuery
from src.modules.media.core.exceptions import InvalidMedia
from src.modules.media.core.services.media_service import get_media_service, MediaService
from src.modules.media.models.dto import MediaDTO
from src.modules.media.models.enums import MediaType
from src.modules.user.core.exports.user_service import get_user_service, UserService
from src.modules.user.core.models.entities.user_entity import UserEntity

from ..exceptions import (
    ProfileCustomNotFoundError,
    ProfileCustomDataError,
    ProfileCustomAlreadyExistsError, NotFoundProfile,
)
from ...models.dto.profile_custom_requests import UpdateProfileRequest
from ...models.dto.profile_custom_responses import GetProfileResponse
from ...models.entities.profile_custom_entity import (
    ProfileCustomEntity,
    ProfileCustomFields,
)
from ..repositories.profile_custom_repository import get_profile_custom_repository, ProfileCustomRepository

logger = get_logger(__name__)


class ProfileCustomService:
    def __init__(self, repository: Optional[ProfileCustomRepository] = None, media_service: Optional[MediaService] = None, user_service: Optional[UserService] = None):
        self._repository = repository or get_profile_custom_repository()
        self._media_service = media_service or get_media_service()
        self._user_service = user_service or get_user_service()

    async def create(
        self,
        user_uuid: str,
        name: Optional[str] = None,
        avatar_uuid: Optional[str] = None,
    ) -> ProfileCustomEntity:
        if user_uuid:
            existing = await self.get(user_uuid=user_uuid)
            if existing:
                raise ProfileCustomAlreadyExistsError(
                    f"Profile already exists for user {user_uuid}"
                )

        entity = ProfileCustomEntity(user_uuid=user_uuid)
        media = None

        if name:
            entity.name = name
        if avatar_uuid:
            entity.avatar_uuid = avatar_uuid
            media = await self._media_service.verify_avatar_url_and_get(avatar_uuid)
            if not media:
                raise ProfileCustomDataError("Media Verify failed")

        created = await self._repository.save(entity)
        if not created:
            raise ProfileCustomDataError("Failed to save profile")

        if media:
            await self._media_service.add_ptr(media.uuid)

        return created

    async def update_by_user(
        self,
        user_uuid: str,
        request: UpdateProfileRequest
    ) -> ProfileCustomEntity:
        entity = await self.get(user_uuid=user_uuid)
        if not entity:
            raise ProfileCustomNotFoundError(f"Profile for user {user_uuid} not found")

        old_media_uuid = None
        has_new_media = False

        if request.name is not None:
            entity.name = request.name
        if request.avatar_media is not None:
            try:
                media_result = await self._media_service.upload_media_and_add_ptr(
                    content=await request.avatar_media.read(),
                    filename=request.avatar_media.filename or "file",
                    content_type=request.avatar_media.content_type,
                    media_type=MediaType.IMAGE,
                )
            except InvalidMedia:
                raise ProfileCustomDataError("Avatar upload failed")

            if media_result.success:
                old_media_uuid = entity.avatar_uuid
                entity.avatar_uuid = media_result.media.uuid
                has_new_media = True
            else:
                raise ProfileCustomDataError("Avatar upload failed")
        if request.banner_color is not None:
            entity.banner_color = request.banner_color
        if request.gender is not None:
            entity.gender = request.gender
        if request.bio is not None:
            entity.bio = request.bio
        entity.updated_at = datetime.now(timezone.utc)

        result = True
        if request.username:
            result = await self._user_service.update(user_uuid=user_uuid, username=request.username)

        updated = await self._repository.save(entity)
        if not updated or not result:
            raise ProfileCustomDataError("Failed to update profile")

        if has_new_media and old_media_uuid:
            await self._media_service.remove_ptr(old_media_uuid)

        return updated

    async def delete_by_user(self, user_uuid: str) -> bool:
        entity = await self.get(user_uuid=user_uuid)
        if not entity:
            raise ProfileCustomNotFoundError(f"Profile for user {user_uuid} not found")

        query = SqlQuery[ProfileCustomFields]()
        query.add_filter(ProfileCustomFields.UUID, entity.uuid)
        deleted = await self._repository.delete(query)

        if not deleted:
            raise ProfileCustomDataError("Failed to delete profile")

        if entity.avatar_uuid:
            await self._repository.remove_ptr(entity.avatar_uuid)

        return True

    async def get_me_profile_response(
            self,
            profile_uuid: Optional[str] = None,
            user_uuid: Optional[str] = None,
    ) -> GetProfileResponse:
        query = SqlQuery[ProfileCustomFields]()
        if profile_uuid:
            query.add_filter(ProfileCustomFields.UUID, profile_uuid)
        if user_uuid:
            query.add_filter(field=ProfileCustomFields.USER_UUID, value=user_uuid)

        entity = await self._repository.get(query)
        user = await self._user_service.get_user_by_uuid(entity.user_uuid)

        if not entity or not user:
            raise NotFoundProfile()

        media_dto = await self._media_service.get_media(entity.avatar_uuid)

        return GetProfileResponse(profile=entity, username=user.username, media=media_dto)

    async def get_responses_by_user_uuids(
            self, user_uuids: List[str]
    ) -> Dict[str, GetProfileResponse]:
        if not user_uuids:
            return {}

        profiles = await self._repository.get_by_user_uuids(user_uuids)
        if not profiles:
            return {}

        profiles_by_user: Dict[str, ProfileCustomEntity] = {
            p.user_uuid: p for p in profiles if p and p.user_uuid
        }
        if not profiles_by_user:
            return {}

        uuids = list(profiles_by_user.keys())

        users_raw = await gather(
            *(self._user_service.get_user_by_uuid(uid) for uid in uuids),
            return_exceptions=True,
        )
        users_map: Dict[str, UserEntity] = {}
        for uid, u in zip(uuids, users_raw):
            users_map[uid] = u

        avatar_to_user: Dict[str, str] = {
            p.avatar_uuid: uid
            for uid, p in profiles_by_user.items()
            if p.avatar_uuid
        }
        media_map: Dict[str, MediaDTO] = {}
        if avatar_to_user:
            avatars = list(avatar_to_user.keys())
            media_raw = await gather(
                *(self._media_service.get_media(a) for a in avatars),
                return_exceptions=True,
            )
            for a, m in zip(avatars, media_raw):
                media_map[a] = m

        result: Dict[str, GetProfileResponse] = {}
        for user_uuid, profile in profiles_by_user.items():
            user = users_map.get(user_uuid)
            if not user:
                continue
            result[user_uuid] = GetProfileResponse(
                profile=profile,
                username=user.username,
                media=media_map.get(profile.avatar_uuid) if profile.avatar_uuid else None,
            )
        return result

    async def get(
            self,
            profile_uuid: Optional[str] = None,
            user_uuid: Optional[str] = None,
    ) -> Optional[ProfileCustomEntity]:
        query = SqlQuery[ProfileCustomFields]()
        if profile_uuid:
            query.add_filter(ProfileCustomFields.UUID, profile_uuid)
        if user_uuid:
            query.add_filter(field=ProfileCustomFields.USER_UUID, value=user_uuid)

        entity = await self._repository.get(query)
        return entity

    async def get_by_user_uuid(
        self, user_uuid: str
    ) -> Optional[ProfileCustomEntity]:
        return await self.get(user_uuid=user_uuid)

    async def get_by_user_uuids(
            self, user_uuids: List[str]
    ) -> Dict[str, ProfileCustomEntity]:
        if not user_uuids:
            return {}
    
        profiles = await self._repository.get_by_user_uuids(user_uuids)
    
        result: Dict[str, ProfileCustomEntity] = {}
        for profile in profiles:
            if profile and profile.user_uuid:
                result[profile.user_uuid] = profile
        return result

    def get_repository(self) -> ProfileCustomRepository:
        return self._repository


def get_profile_custom_service() -> ProfileCustomService:
    return ProfileCustomService()
