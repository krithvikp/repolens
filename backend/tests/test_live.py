"""Checks against the real GitHub API. Run with ``pytest -m live -s``.

Set ``LIVE_REPOSITORIES`` to choose the repositories, as names separated by spaces.
"""

import asyncio
import os

import pytest

from app.analysis.engine import build_report
from app.config import Settings
from app.github.client import GitHubClient, build_http_client
from app.github.collector import RepositoryCollector
from app.github.urls import parse_repository_url
from app.services.analysis import utc_now

# Tiny, large, very busy, and one whose owner shares community files between projects.
DEFAULT = "octocat/Hello-World pallets/flask spf13/cobra vitejs/vite microsoft/vscode"
REPOSITORIES = (os.environ.get("LIVE_REPOSITORIES") or DEFAULT).split()


@pytest.mark.live
@pytest.mark.parametrize("name", REPOSITORIES)
def test_analyses_a_real_repository(name: str) -> None:
    async def run():
        async with build_http_client(Settings.from_env()) as http:
            collector = RepositoryCollector(GitHubClient(http))
            return await collector.collect(parse_repository_url(name))

    report = build_report(asyncio.run(run()).snapshot, now=utc_now())
    print(f"\n{name}: {report.overall.score}")
    for indicator in report.indicators:
        print(f"  {indicator.label}: {indicator.score}")
        for check in indicator.checks:
            print(f"    {check.status:<14} {check.label}: {check.detail}")
    for gap in report.data_gaps:
        print(f"  gap: {gap.section}: {gap.reason}")

    # Statistics may be pending, but every response must have had the expected shape.
    assert not [g for g in report.data_gaps if "could not be read" in g.reason]
    if (report.repository.open_issues or 0) > 100:
        issues = next(i for i in report.indicators if i.id == "issues")
        assert issues.score is not None, "a busy tracker has enough issues to judge"
