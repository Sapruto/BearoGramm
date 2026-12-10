import mimetypes
from pathlib import Path
from typing import Optional, Tuple
import magic
from py_svg_hush import filter_svg

from src.core.logger import get_logger
from src.core.settings import Settings
from ...models.enums import MediaType

logger = get_logger(__name__)

TEXT_BASED_MIMES = {
    "text/plain",
    "text/csv",
    "text/markdown",
    "text/x-markdown",
    "text/tab-separated-values",
    "text/html",
    "text/xml",
    "application/json",
    "application/xml",
    "application/x-yaml",
    "text/yaml",
}


class MediaValidator:
    def __init__(self):
        self.max_file_size_in_bytes = Settings.MEDIA_VALIDATOR.MAX_FILE_SIZE_IN_MB * 1024 * 1024
        self._magic = magic.Magic(mime=True)

    @staticmethod
    def _normalize_mime(mime: Optional[str]) -> str:
        if not mime:
            return ""
        return mime.split(";")[0].strip().lower()

    def detect_mime(self, content: bytes) -> str:
        if not content:
            return "text/plain"
        return self._magic.from_buffer(content[:2048])

    def detect_extension(self, content: bytes) -> Optional[str]:
        mime = self.detect_mime(content)
        return mimetypes.guess_extension(mime)

    def validate_other(
        self, content: bytes, content_type: str, media_type: MediaType
    ) -> Tuple[bool, Optional[str]]:
        if not content:
            return False, "File is empty"

        if len(content) > self.max_file_size_in_bytes:
            size_mb = self.max_file_size_in_bytes // (1024 * 1024)
            return False, f"File too large. Maximum size: {size_mb}MB"

        if media_type == MediaType.IMAGE:
            detected_mime = self.detect_mime(content)
            if not detected_mime.startswith(("image/", "video/")):
                return False, f"Invalid media file: expected image or video, got '{detected_mime}'"

        return True, None

    def _is_mime_compatible(self, declared: str, detected: str) -> bool:
        if detected == declared:
            return True

        if detected == "text/plain" and (
            declared.startswith("text/") or declared in TEXT_BASED_MIMES
        ):
            return True

        if declared in TEXT_BASED_MIMES and detected in TEXT_BASED_MIMES:
            return True

        return False

    def validate_file_with_xss(
        self,
        content: bytes,
        declared_content_type: str,
    ) -> Tuple[bool, bytes, str, str]:
        if not content:
            return False, content, "", "File is empty"

        declared_mime = self._normalize_mime(declared_content_type)

        try:
            detected_mime = self.detect_mime(content)
        except Exception as e:
            logger.error(f"magic detection failed: {e}")
            return False, content, "", "File type detection failed"

        is_svg = (
            detected_mime == "image/svg+xml"
            or declared_mime == "image/svg+xml"
        )
        if is_svg:
            if detected_mime not in ("image/svg+xml", "text/plain", "text/xml", "application/xml"):
                logger.warning(
                    f"MIME mismatch for SVG: declared={declared_mime}, "
                    f"detected={detected_mime}"
                )
                return False, content, detected_mime, "File type mismatch"

            try:
                sanitized = filter_svg(content)
            except Exception as e:
                logger.warning(f"SVG sanitization failed: {e}")
                return False, content, detected_mime, "Invalid SVG"

            return True, sanitized, "image/svg+xml", ""

        if declared_mime and declared_mime != "application/octet-stream":
            if not self._is_mime_compatible(declared_mime, detected_mime):
                logger.warning(
                    f"MIME mismatch: declared={declared_mime}, "
                    f"detected={detected_mime}"
                )
                return False, content, detected_mime, "File type mismatch"

        final_mime = (
            declared_mime
            if detected_mime == "text/plain" and declared_mime in TEXT_BASED_MIMES
            else detected_mime
        )
        return True, content, final_mime, ""

    def get_file_extension(self, filename: str) -> str:
        return Path(filename).suffix.lower()

    def is_within_size_limit(self, content: bytes) -> bool:
        return len(content) <= self.max_file_size_in_bytes


def get_default_media_validator() -> MediaValidator:
    return MediaValidator()
