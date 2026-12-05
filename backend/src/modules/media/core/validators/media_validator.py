import mimetypes
from pathlib import Path
from typing import Optional, Tuple
import magic
from py_svg_hush import filter_svg

from src.core.logger import get_logger
from src.core.settings import Settings
from ...models.enums import MediaType

logger = get_logger(__name__)


class MediaValidator:
    def __init__(self):
        self.max_file_size = Settings.MEDIA_VALIDATOR.MAX_FILE_SIZE_IN_BYTES
        self._magic = magic.Magic(mime=True)

    def detect_mime(self, content: bytes) -> str:
        return self._magic.from_buffer(content[:2048])

    def detect_extension(self, content: bytes) -> Optional[str]:
        mime = self.detect_mime(content)
        return mimetypes.guess_extension(mime)

    def validate_other(self, content: bytes, content_type: str, media_type: MediaType) -> Tuple[bool, Optional[str]]:
        if not content:
            return False, "File is empty"

        if len(content) > self.max_file_size:
            size_mb = self.max_file_size // (1024 * 1024)
            return False, f"File too large. Maximum size: {size_mb}MB"

        if media_type == MediaType.IMAGE:
            detected_mime = self.detect_mime(content)
            if not detected_mime.startswith(("image/", "video/")):
                return False, f"Invalid media file: expected image or video, got '{detected_mime}'"

        return True, None

    def validate_file_with_xss(
        self,
        content: bytes,
        declared_content_type: str,
    ) -> Tuple[bool, bytes, str, str]:
        try:
            detected_mime = self.detect_mime(content)
        except Exception as e:
            logger.error(f"magic detection failed: {e}")
            return False, content, "", "File type detection failed"

        is_svg = (
            detected_mime == "image/svg+xml"
            or declared_content_type == "image/svg+xml"
        )
        if is_svg:
            if detected_mime != "image/svg+xml":
                logger.warning(
                    f"MIME mismatch: declared={declared_content_type}, "
                    f"detected={detected_mime}"
                )
                return False, content, detected_mime, "File type mismatch"

            try:
                sanitized = filter_svg(content)
            except Exception as e:
                logger.warning(f"SVG sanitization failed: {e}")
                return False, content, detected_mime, "Invalid SVG"

            return True, sanitized, "image/svg+xml", ""

        if declared_content_type and declared_content_type != "application/octet-stream":
            if detected_mime != declared_content_type:
                logger.warning(
                    f"MIME mismatch: declared={declared_content_type}, "
                    f"detected={detected_mime}"
                )
                return False, content, detected_mime, "File type mismatch"

        return True, content, detected_mime, ""

    def get_file_extension(self, filename: str) -> str:
        return Path(filename).suffix.lower()

    def is_within_size_limit(self, content: bytes) -> bool:
        return len(content) <= self.max_file_size


def get_default_media_validator() -> MediaValidator:
    return MediaValidator()
