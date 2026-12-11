import mimetypes
from typing import Optional, NamedTuple

import magic
from py_svg_hush import filter_svg

from src.core.logger import get_logger
from src.core.settings import Settings
from ...models.enums import MediaType

logger = get_logger(__name__)

SVG = "image/svg+xml"
ACTIVE = {"text/html", "application/xhtml+xml", "text/xml", "application/xml"}
FALLBACK = "application/octet-stream"


class ValidationResult(NamedTuple):
    ok: bool
    content: bytes
    mime: str = FALLBACK
    error: str = ""


class MediaValidator:
    def __init__(self):
        self.max_file_size = Settings.MEDIA_VALIDATOR.MAX_FILE_SIZE_IN_MB * 1024 * 1024

    @staticmethod
    def detect_mime(content: bytes, filename: str = "") -> str:
        detected = magic.from_buffer(content[:16384], mime=True)
        if detected == "text/plain" and filename:
            guessed, _ = mimetypes.guess_type(filename)
            return guessed or detected
        return detected

    def validate(
            self,
            content: bytes,
            filename: str = "",
            media_type: Optional[MediaType] = None,
    ) -> ValidationResult:
        if not content:
            return ValidationResult(False, content, error="File is empty")
        if len(content) > self.max_file_size:
            mb = self.max_file_size // (1024 * 1024)
            return ValidationResult(False, content, error=f"File too large. Maximum size: {mb}MB")

        try:
            mime = self.detect_mime(content, filename)
        except Exception as e:
            logger.warning(f"magic detection failed: {e}")
            mime = FALLBACK

        if media_type == MediaType.IMAGE and not mime.startswith(("image/", "video/")):
            return ValidationResult(False, content, mime, f"Expected image or video, got '{mime}'")

        if mime == SVG:
            try:
                content = filter_svg(content)
            except Exception as e:
                logger.warning(f"SVG sanitization failed: {e}")
                mime = FALLBACK
        elif mime in ACTIVE:
            mime = FALLBACK

        return ValidationResult(True, content, mime)


def get_default_media_validator() -> MediaValidator:
    return MediaValidator()
