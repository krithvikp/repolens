"""Application configuration, read from environment variables."""

import os
from collections.abc import Mapping
from datetime import timedelta

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

ENV_PREFIX = "REPOLENS_"


class Settings(BaseModel):
    """Validated settings. Each field maps to ``REPOLENS_<FIELD NAME>``."""

    model_config = ConfigDict(frozen=True)

    github_token: SecretStr | None = None
    database_url: str = "sqlite:///./repolens.db"
    cache_ttl_minutes: int = Field(default=360, ge=1)
    partial_cache_ttl_minutes: int = Field(default=10, ge=1)
    min_refresh_minutes: int = Field(default=5, ge=0)
    github_timeout_seconds: float = Field(default=20, gt=0)
    github_concurrency: int = Field(default=4, ge=1, le=10)
    log_level: str = "INFO"

    @field_validator("log_level")
    @classmethod
    def _known_log_level(cls, value: str) -> str:
        level = value.upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("must be DEBUG, INFO, WARNING, ERROR or CRITICAL")
        return level

    @property
    def cache_ttl(self) -> timedelta:
        return timedelta(minutes=self.cache_ttl_minutes)

    @property
    def partial_cache_ttl(self) -> timedelta:
        return timedelta(minutes=self.partial_cache_ttl_minutes)

    @property
    def min_refresh_interval(self) -> timedelta:
        return timedelta(minutes=self.min_refresh_minutes)

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "Settings":
        """Build settings from the environment. Blank values count as unset."""
        source = os.environ if environ is None else environ
        values = {
            name: source[key].strip()
            for name in cls.model_fields
            if (key := ENV_PREFIX + name.upper()) in source and source[key].strip()
        }
        return cls.model_validate(values)
