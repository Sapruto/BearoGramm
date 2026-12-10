class MediaServiceError(Exception):
    pass


class StorageError(MediaServiceError):
    pass


class NotFoundError(MediaServiceError):
    pass


class InvalidMedia(MediaServiceError):
    pass


class StorageUploadException(MediaServiceError):
    pass


class RepositorySaveException(MediaServiceError):
    pass
