from fastapi import Form
from typing import Annotated, Union
from pydantic import BaseModel, Field, field_validator

from src.modules.user.auth.core.registry.factory import AuthCreator


class SendCodeRequest(BaseModel):
    creator: AuthCreator = Field(
        description="Auth creator payload (phone, email, etc.)",
    )


class VerifyCodeRequest(BaseModel):
    creator: AuthCreator = Field(
        description="Auth creator payload (phone, email, etc.)",
    )
    credential: str = Field(
        description="Credential to verify: code, token, password, etc.",
        min_length=1,
    )

    @field_validator("credential")
    @classmethod
    def validate_credential(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Credential cannot be empty")
        return v


class CreateProfileRequest(BaseModel):
    token: str = Field(description="Token to setup profile")
    username: str = Field(
        description="Initial profile username chosen by the user",
        min_length=1,
    )

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Username cannot be empty")
        return v

    @classmethod
    def as_form(
        cls,
        token: str = Form(...),
        username: str = Form(...),
    ):
        return cls(token=token, username=username)
