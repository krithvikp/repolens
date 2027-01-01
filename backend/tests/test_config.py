import pytest
from pydantic import ValidationError

from app.config import Settings


def test_defaults() -> None:
    settings = Settings.from_env({})
    assert settings.github_token is None
    assert settings.database_url.startswith("sqlite")


def test_reads_prefixed_variables_and_skips_blanks() -> None:
    settings = Settings.from_env(
        {
            "REPOLENS_CACHE_TTL_MINUTES": "15",
            "REPOLENS_GITHUB_TOKEN": "  ",
            "REPOLENS_LOG_LEVEL": "debug",
            "CACHE_TTL_MINUTES": "99",
        }
    )
    assert settings.cache_ttl_minutes == 15
    assert settings.github_token is None
    assert settings.log_level == "DEBUG"


@pytest.mark.parametrize("name", ["CACHE_TTL_MINUTES", "GITHUB_CONCURRENCY", "LOG_LEVEL"])
def test_rejects_bad_values(name: str) -> None:
    with pytest.raises(ValidationError):
        Settings.from_env({f"REPOLENS_{name}": "-1"})
