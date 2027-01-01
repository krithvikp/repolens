"""Retrieval of repository data, and GitHub API failures."""

import asyncio

import httpx
import pytest

from app.config import Settings
from app.errors import (
    GitHubAuthenticationFailed,
    GitHubRateLimited,
    GitHubUnavailable,
    RepoLensError,
    RepositoryBlocked,
    RepositoryNotFound,
)
from app.github.client import build_http_client
from app.github.collector import REQUESTS_PER_ANALYSIS
from tests.fake_github import BASE, NOW, commit, issue


def test_collects_a_repository(github, collect) -> None:
    result = collect()
    repository = result.snapshot.repository
    assert (repository.owner, repository.name) == ("acme", "widget")
    assert repository.licence.spdx_id == "MIT"
    assert repository.homepage is None
    assert result.rate_limit.remaining == 4000
    assert all(r.method == "GET" for r in github.requests)
    assert len(github.requests) <= REQUESTS_PER_ANALYSIS + 1


def test_pull_requests_are_not_counted_as_issues(collect) -> None:
    numbers = {i.number for i in collect().snapshot.recent_issues.value.items}
    assert 900 not in numbers
    assert 13 in numbers


def test_drafts_are_not_releases(collect) -> None:
    assert [r.tag for r in collect().snapshot.releases.value.items] == ["v2.0.0"]


def test_deleted_accounts_become_ghost(github, collect) -> None:
    github.issues = [{**issue(1, 5), "user": None}]
    assert collect().snapshot.recent_issues.value.items[0].author == "ghost"


@pytest.mark.parametrize(
    ("changes", "status"),
    [({"private": True}, 200), ({"visibility": "internal"}, 200), (None, 404)],
)
def test_private_and_missing_look_the_same(github, collect, changes, status) -> None:
    if changes is None:
        github.fail(BASE, status)
    else:
        github.routes[BASE].update(changes)
    with pytest.raises(RepositoryNotFound) as caught:
        collect()
    assert caught.value.message == RepositoryNotFound().message
    assert len(github.requests) == 1, "must not read anything else"


@pytest.mark.parametrize(
    ("status", "expected"),
    [(401, GitHubAuthenticationFailed), (451, RepositoryBlocked), (403, GitHubUnavailable)],
)
def test_repository_errors(github, collect, status, expected) -> None:
    github.fail(BASE, status)
    with pytest.raises(expected):
        collect()


def test_server_errors_are_retried_then_reported(github, collect) -> None:
    github.fail(BASE, 503)
    with pytest.raises(GitHubUnavailable):
        collect()
    assert len(github.requests) == 3


def test_network_failure(github, collect) -> None:
    github.routes[BASE] = httpx.ConnectError("no route")
    with pytest.raises(GitHubUnavailable):
        collect()


def test_primary_rate_limit_reports_reset_time(github, collect) -> None:
    github.remaining = 0
    github.fail(BASE, 403, "API rate limit exceeded")
    with pytest.raises(GitHubRateLimited) as caught:
        collect()
    assert (caught.value.reset_at - NOW).total_seconds() == 3600


def test_secondary_rate_limit_uses_retry_after(github, collect) -> None:
    github.headers[BASE] = {"retry-after": "60"}
    github.fail(BASE, 403, "You have exceeded a secondary rate limit")
    with pytest.raises(GitHubRateLimited) as caught:
        collect()
    assert caught.value.reset_at is not None


def test_stops_early_when_too_few_requests_remain(github, collect) -> None:
    github.remaining = REQUESTS_PER_ANALYSIS - 1
    with pytest.raises(GitHubRateLimited):
        collect()
    assert len(github.requests) == 1


def test_rate_limit_part_way_fails_the_whole_analysis(github, collect) -> None:
    github.fail(f"{BASE}/releases", 429)
    with pytest.raises(GitHubRateLimited):
        collect()


def test_one_failing_resource_becomes_a_gap(github, collect) -> None:
    github.fail(f"{BASE}/contributors", 403, "The history is too large to list contributors")
    snapshot = collect().snapshot
    assert snapshot.contributors.value is None
    assert "403" in snapshot.contributors.reason
    assert snapshot.tree.value is not None


def test_unexpected_response_shape_becomes_a_gap(github, collect) -> None:
    github.routes[f"{BASE}/releases"] = [{"unexpected": True, "published_at": "not a date"}]
    assert collect().snapshot.releases.value is None


def test_pending_statistics_are_retried_then_reported(github, collect) -> None:
    github.fail(f"{BASE}/stats/participation", 202)
    snapshot = collect().snapshot
    assert "still calculating" in snapshot.weekly_commits.reason
    calls = [r for r in github.requests if r.url.path.endswith("participation")]
    assert len(calls) == 4


def test_empty_repository(github, collect) -> None:
    github.fail(f"{BASE}/git/trees/HEAD", 409, "Git Repository is empty.")
    github.fail(f"{BASE}/commits", 409, "Git Repository is empty.")
    github.fail(f"{BASE}/readme", 404)
    github.routes[f"{BASE}/contributors"] = httpx.Response(204)
    snapshot = collect().snapshot
    assert snapshot.tree.value.paths == ()
    assert snapshot.commits.value.items == ()
    assert snapshot.readme.value.path is None
    assert snapshot.contributors.value.total == 0


def test_contributor_total_comes_from_pagination(github, collect) -> None:
    url = f"https://api.github.com{BASE}/contributors?page="
    github.headers[f"{BASE}/contributors"] = {
        "link": f'<{url}2>; rel="next", <{url}437>; rel="last"'
    }
    contributors = collect().snapshot.contributors.value
    assert contributors.capped
    assert contributors.total == 437


def test_unlinked_commits_use_the_git_name(github, collect) -> None:
    github.routes[f"{BASE}/commits"] = [commit(None, 1, name="Dana")]
    assert collect().snapshot.commits.value.items[0].author == "Dana"


def test_token_is_sent_but_never_shown() -> None:
    settings = Settings.from_env({"REPOLENS_GITHUB_TOKEN": "s3cret"})
    client = build_http_client(settings)
    assert client.headers["Authorization"] == "Bearer s3cret"
    assert "s3cret" not in repr(settings)
    asyncio.run(client.aclose())


def test_token_is_dropped_on_redirect_to_another_host() -> None:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.host == "api.github.com":
            return httpx.Response(302, headers={"location": "https://elsewhere.example/"})
        return httpx.Response(200)

    async def run() -> None:
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handle),
            headers={"Authorization": "Bearer s3cret"},
            follow_redirects=True,
        ) as client:
            await client.get("https://api.github.com/x")

    asyncio.run(run())
    assert "authorization" not in seen[1].headers


def test_error_messages_are_written_for_users() -> None:
    assert issubclass(RepositoryNotFound, RepoLensError)
    assert "private" in RepositoryNotFound().message
