from enum import Enum
from pydantic import BaseModel


class AuthFields(str, Enum):
    def __str__(self):
        return self.value


class AuthEntity(BaseModel):
    pass
