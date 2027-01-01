import pytest

from app.errors import InvalidRepositoryUrl
from app.github.urls import parse_repository_url


@pytest.mark.parametrize(
    "address",
    [
        "https://github.com/acme/widget",
        "http://www.github.com/acme/widget/",
        "https://GitHub.com/acme/widget.git",
        "https://github.com/acme/widget/issues/12?q=x#top",
        "https://github.com/acme/widget/tree/main/src",
        "github.com/acme/widget",
        "git@github.com:acme/widget.git",
        "  acme/widget  ",
    ],
)
def test_accepts_common_forms(address: str) -> None:
    assert parse_repository_url(address).full_name == "acme/widget"


@pytest.mark.parametrize("name", ["next.js", ".github", "a_b-c", "x" * 100])
def test_accepts_unusual_names(name: str) -> None:
    assert parse_repository_url(f"https://github.com/acme/{name}").name == name


@pytest.mark.parametrize(
    "address",
    [
        "",
        "   ",
        "widget",
        "https://github.com",
        "https://github.com/acme",
        "https://gitlab.com/acme/widget",
        "https://github.com.evil.example/acme/widget",
        "https://evil.example/github.com/acme/widget",
        "https://github.com@evil.example/acme/widget",
        "https://token:secret@github.com/acme/widget",
        "https://github.com:8080/acme/widget",
        "https://github.com:port/acme/widget",
        "ftp://github.com/acme/widget",
        "javascript:alert(1)",
        "https://github.com/topics/python",
        "https://github.com/-acme/widget",
        "https://github.com/acme/..",
        "https://github.com/acme/wid%2Fget",
        "https://github.com/acme/wid get",
        f"https://github.com/acme/{'x' * 101}",
        "acme/widget/extra",
    ],
)
def test_rejects_everything_else(address: str) -> None:
    with pytest.raises(InvalidRepositoryUrl):
        parse_repository_url(address)


def test_key_ignores_case() -> None:
    first = parse_repository_url("Acme/Widget")
    assert first.key == parse_repository_url("acme/widget").key
