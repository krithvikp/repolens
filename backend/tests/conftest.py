import asyncio
from collections.abc import Callable
from datetime import datetime

import pytest

from app.analysis.engine import build_report
from app.github.client import GitHubClient
from app.github.collector import Collected, RepositoryCollector
from app.github.urls import RepositoryRef
from app.schemas import AnalysisReport, Check
from tests.fake_github import NOW, FakeGitHub

REF = RepositoryRef("acme", "widget")


async def no_sleep(_: float) -> None:
    return None


def collector_for(github: FakeGitHub) -> RepositoryCollector:
    return RepositoryCollector(GitHubClient(github.http(), sleep=no_sleep))


@pytest.fixture
def github() -> FakeGitHub:
    return FakeGitHub()


@pytest.fixture
def collect(github: FakeGitHub) -> Callable[[], Collected]:
    return lambda: asyncio.run(collector_for(github).collect(REF, now=NOW))


@pytest.fixture
def analyse(collect: Callable[[], Collected]) -> Callable[..., AnalysisReport]:
    def run(now: datetime = NOW) -> AnalysisReport:
        return build_report(collect().snapshot, now=now)

    return run


def check(report: AnalysisReport, check_id: str) -> Check:
    return next(c for i in report.indicators for c in i.checks if c.id == check_id)


def score(report: AnalysisReport, indicator_id: str) -> int | None:
    return next(i.score for i in report.indicators if i.id == indicator_id)
