"""A check against the real GitHub API. Run with ``pytest -m live``."""

import asyncio

import pytest

from app.analysis.engine import build_report
from app.config import Settings
from app.github.client import GitHubClient, build_http_client
from app.github.collector import RepositoryCollector
from app.github.urls import RepositoryRef
from app.services.analysis import utc_now


@pytest.mark.live
def test_analyses_a_real_repository() -> None:
    async def run():
        async with build_http_client(Settings.from_env()) as http:
            collector = RepositoryCollector(GitHubClient(http))
            return await collector.collect(RepositoryRef("octocat", "Hello-World"))

    report = build_report(asyncio.run(run()).snapshot, now=utc_now())
    assert report.repository.owner == "octocat"
    assert report.repository.stars > 0
    # Statistics may be pending, but every response must have had the expected shape.
    assert not [g for g in report.data_gaps if "could not be read" in g.reason]
