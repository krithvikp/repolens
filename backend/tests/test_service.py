"""Caching, refreshing and sharing of analyses."""

import asyncio
from datetime import datetime, timedelta

import pytest

from app.config import Settings
from app.errors import GitHubRateLimited, RepositoryNotFound
from app.services.analysis import AnalysisService
from tests.conftest import REF, collector_for
from tests.fake_github import BASE, HEALTHY_TREE, NOW, FakeGitHub, MemoryStore


class Harness:
    def __init__(self, github: FakeGitHub) -> None:
        self.github = github
        self.now = NOW
        self.store = MemoryStore()
        self.service = AnalysisService(
            collector_for(github), self.store, Settings(), clock=self._clock
        )

    def _clock(self) -> datetime:
        return self.now

    def run(self, *, after: int = 0, refresh: bool = False):
        self.now += timedelta(minutes=after)
        return asyncio.run(self.service.analyse(REF, refresh=refresh))


@pytest.fixture
def harness(github: FakeGitHub) -> Harness:
    return Harness(github)


def test_saved_report_is_reused_until_it_expires(harness) -> None:
    assert not harness.run().cached
    assert harness.run(after=359).cached
    assert not harness.run(after=2).cached


def test_refresh_is_ignored_just_after_an_analysis(harness) -> None:
    harness.run()
    assert harness.run(after=4, refresh=True).cached
    assert not harness.run(after=2, refresh=True).cached


def test_incomplete_reports_expire_sooner(harness) -> None:
    harness.github.fail(f"{BASE}/stats/participation", 202)
    assert harness.run().report.data_gaps
    assert not harness.run(after=11).cached


def test_permanent_gaps_do_not_shorten_the_cache(harness) -> None:
    harness.github.fail(f"{BASE}/community/profile", 404)
    assert harness.run().report.data_gaps
    assert harness.run(after=11).cached


def test_old_report_is_shown_when_github_is_rate_limited(harness) -> None:
    harness.run()
    harness.github.fail(BASE, 429)
    response = harness.run(after=1000)
    assert response.cached
    assert "rate limit" in response.stale_reason


def test_rate_limit_without_a_saved_report(harness) -> None:
    harness.github.fail(BASE, 429)
    with pytest.raises(GitHubRateLimited):
        harness.run()


def test_report_is_deleted_when_a_repository_becomes_private(harness) -> None:
    harness.run()
    harness.github.routes[BASE]["private"] = True
    with pytest.raises(RepositoryNotFound):
        harness.run(after=1000)
    assert harness.store.reports == {}
    assert harness.store.scores == {}


def test_history_is_forgotten_even_when_the_report_has_expired(harness) -> None:
    harness.run()
    harness.store.reports.clear()
    harness.github.fail(BASE, 404)
    with pytest.raises(RepositoryNotFound):
        harness.run()
    assert harness.store.scores == {}


def test_history_says_which_checks_changed_the_score(harness) -> None:
    assert [p.changes for p in harness.run().history] == [[]]
    harness.github.set_tree([p for p in HEALTHY_TREE if p != "SECURITY.md"])
    history = harness.run(after=1000).history
    assert history[1].score < history[0].score
    change = history[1].changes[0]
    assert (change.id, change.before, change.after) == ("security", 8, 0)
    assert change.detail == "No SECURITY file was found in this repository."
    assert harness.run().history == history, "cached reports have it too"


def test_reports_with_temporary_gaps_stay_out_of_the_history(harness) -> None:
    harness.github.fail(f"{BASE}/stats/participation", 202)
    assert harness.run().history == []


def test_simultaneous_requests_share_one_analysis(harness) -> None:
    async def run():
        return await asyncio.gather(*(harness.service.analyse(REF) for _ in range(5)))

    responses = asyncio.run(run())
    assert sum(not r.cached for r in responses) == 1
    assert sum(r.url.path == BASE for r in harness.github.requests) == 1
