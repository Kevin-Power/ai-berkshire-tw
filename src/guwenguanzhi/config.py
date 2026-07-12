from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings with trading rejected as a hard invariant."""

    model_config = SettingsConfigDict(
        env_prefix="GWI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    data_provider: Literal["demo", "twse", "official"] = "demo"
    database_url: str = "sqlite:///./local/guwenguanzhi.db"
    http_timeout_seconds: float = Field(default=15.0, gt=0, le=60)
    http_user_agent: str = "guwenguanzhi/0.1 (+research-only)"
    trading_enabled: bool = False
    admin_api_key: SecretStr | None = None

    @field_validator("trading_enabled")
    @classmethod
    def reject_trading(cls, value: bool) -> bool:
        if value:
            raise ValueError("Trading is not implemented or permitted in this research platform")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
