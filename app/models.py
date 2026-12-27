import re

from pydantic import BaseModel, Field, field_validator

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
HEADER_INJECTION_REGEX = re.compile(r"[\r\n\x00]")


class ContactMessage(BaseModel):
    """Validated contact form payload with injection checks and honeypot."""

    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=254)
    message: str = Field(..., min_length=1, max_length=5000)
    # Hidden bot-trap honeypot field (should always remain empty for humans)
    website: str = Field(default="", max_length=200)

    @field_validator("name", "email", "message", "website", mode="before")
    @classmethod
    def strip_whitespace(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if HEADER_INJECTION_REGEX.search(value):
            raise ValueError("Invalid characters in name.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, value: str) -> str:
        if HEADER_INJECTION_REGEX.search(value) or not EMAIL_REGEX.match(value):
            raise ValueError("Please provide a valid email address.")
        return value

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if "\x00" in value:
            raise ValueError("Invalid characters in message.")
        return value


class ContactResponse(BaseModel):
    status: str = "ok"
    message: str = "Message Sent!"
