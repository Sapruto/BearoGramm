from pydantic import BaseModel, Field, field_validator


def _validate_phone(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("Phone number cannot be empty")
    if not v.startswith("+"):
        raise ValueError("Phone number must start with +")
    if len(v) < 10:
        raise ValueError("Phone number is too short")
    return v


def _validate_code(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("Code cannot be empty")
    if not v.isdigit():
        raise ValueError("Code must contain only digits")
    if len(v) != 5:
        raise ValueError("Code must be exactly 5 digits")
    return v


class SendCodeRequest(BaseModel):
    phone_number: str = Field(
        description="Phone number in international format",
        examples=["+79001234567"],
    )

    @classmethod
    @field_validator("phone_number")
    def validate_phone(cls, v: str) -> str:
        return _validate_phone(v)


class VerifyCodeRequest(BaseModel):
    phone_number: str = Field(
        description="Phone number in international format",
        examples=["+79001234567"],
    )
    code: str = Field(
        description="5-digit SMS verification code",
        min_length=5,
        max_length=5,
        examples=["12345"],
    )

    @classmethod
    @field_validator("phone_number")
    def validate_phone(cls, v: str) -> str:
        return _validate_phone(v)

    @classmethod
    @field_validator("code")
    def validate_code(cls, v: str) -> str:
        return _validate_code(v)


class CreateProfileRequest(BaseModel):
    phone_number: str = Field(
        description="Phone number in international format",
        examples=["+79001234567"],
    )
    code: str = Field(
        description="5-digit SMS verification code",
        min_length=5,
        max_length=5,
        examples=["12345"],
    )
    username: str = Field(
        description="Initial profile username chosen by the user",
        min_length=1,
    )

    @classmethod
    @field_validator("phone_number")
    def validate_phone(cls, v: str) -> str:
        return _validate_phone(v)

    @classmethod
    @field_validator("code")
    def validate_code(cls, v: str) -> str:
        return _validate_code(v)

    @classmethod
    @field_validator("username")
    def validate_username(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Username cannot be empty")
        return v
