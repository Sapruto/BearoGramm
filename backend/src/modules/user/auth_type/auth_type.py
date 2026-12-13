from enum import Enum


class AuthType(str, Enum):
    PHONE = "phone"
    EMAIL = "email"
    PASSWORD = "password"
    BY_MATH = "by_math"

    def __str__(self):
        return self.value
