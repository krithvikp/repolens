from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from tests.fake_github import BASE, FakeGitHub, MemoryStore

URL = "/api/v1/repositories/acme/widget/analysis"


@pytest.fixture
def api(github: FakeGitHub) -> Iterator[TestClient]:
    app = create_app(Settings(), http=github.http(), store=MemoryStore())
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def test_analyse_by_url(api) -> None:
    response = api.post("/api/v1/analyses", json={"url": "https://github.com/acme/widget"})
    assert response.status_code == 200
    body = response.json()
    assert body["cached"] is False
    assert body["report"]["repository"]["stars"] == 1234
    assert len(body["report"]["indicators"]) == 7


def test_analyse_by_name_uses_the_saved_report(api) -> None:
    first = api.get(URL).json()
    second = api.get(URL).json()
    assert (first["cached"], second["cached"]) == (False, True)
    assert first["report"] == second["report"]


@pytest.mark.parametrize("url", ["", "https://gitlab.com/a/b", "nonsense"])
def test_invalid_url(api, github, url: str) -> None:
    response = api.post("/api/v1/analyses", json={"url": url})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_repository_url"
    assert github.requests == []


def test_invalid_name(api) -> None:
    response = api.get("/api/v1/repositories/topics/python/analysis")
    assert response.json()["error"]["code"] == "invalid_repository_url"


def test_malformed_body(api) -> None:
    response = api.post("/api/v1/analyses", json={"address": "x"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"


def test_missing_repository(api) -> None:
    response = api.get("/api/v1/repositories/acme/nothing/analysis")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "repository_not_found"


def test_rate_limited(api, github) -> None:
    github.headers[BASE] = {"retry-after": "60"}
    github.fail(BASE, 403)
    response = api.get(URL)
    assert response.status_code == 429
    assert 0 < int(response.headers["Retry-After"]) <= 61
    assert response.json()["error"]["retry_at"]


def test_github_down(api, github) -> None:
    github.fail(BASE, 500)
    response = api.get(URL)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "github_unavailable"


def test_unexpected_errors_are_not_exposed(api, github) -> None:
    github.routes[BASE] = RuntimeError("internal detail")
    response = api.get(URL)
    assert response.status_code == 500
    assert "internal detail" not in response.text


def test_methodology(api) -> None:
    body = api.get("/api/v1/methodology").json()
    assert len(body["indicators"]) == 7
    assert body["scoring"]


def test_health(api, github) -> None:
    assert api.get("/api/v1/health").json() == {
        "status": "ok",
        "version": "0.1.0",
        "github_authenticated": False,
    }
    assert github.requests == []
