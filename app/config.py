from typing import Literal

from pydantic import EmailStr, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    jwt_secret_key: SecretStr
    app_env: Literal["development", "test", "production"] = "development"
    bootstrap_admin_email: EmailStr
    bootstrap_admin_password: SecretStr
    access_token_expire_seconds: int = Field(default=3600, ge=60, le=86400)

    @field_validator("jwt_secret_key")
    @classmethod
    def secure_jwt_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32 or "CHANGE_ME" in value.get_secret_value():
            raise ValueError("JWT_SECRET_KEY must contain at least 32 random characters")
        return value

    @field_validator("bootstrap_admin_password")
    @classmethod
    def secure_admin_password(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 12 or "CHANGE_ME" in value.get_secret_value():
            raise ValueError("BOOTSTRAP_ADMIN_PASSWORD must contain at least 12 characters")
        return value
