class BaseUowError(Exception):
    pass


class UowBeginWithoutEnd(BaseUowError):
    def __init__(self, message: str = "Try begin uow without end"):
        super().__init__(message)
