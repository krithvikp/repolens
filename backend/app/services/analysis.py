"""Coordinates saved reports, GitHub and the analysis engine."""

import asyncio
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from weakref import WeakValueDictionary

from app.analysis.engine import build_report
from app.analysis.history import record_of, timeline
from app.config import Settings
from app.db.store import ReportStore
from app.errors import GitHubRateLimited, GitHubUnavailable, RepositoryBlocked, RepositoryNotFound
from app.github.collector import RepositoryCollector
from app.github.urls import RepositoryRef
from app.schemas import AnalysisReport, AnalysisResponse

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    return datetime.now(UTC)


class AnalysisService:
    def __init__(
        self,
        collector: RepositoryCollector,
        store: ReportStore,
        settings: Settings,
        *,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._collector = collector
        self._store = store
        self._settings = settings
        self._clock = clock
        self._locks: WeakValueDictionary[str, asyncio.Lock] = WeakValueDictionary()

    @property
    def authenticated(self) -> bool:
        return self._collector.authenticated

    async def analyse(self, ref: RepositoryRef, *, refresh: bool = False) -> AnalysisResponse:
        """Return a current report, reusing a saved one where possible.

        Simultaneous requests for one repository wait for a single analysis.
        """
        lock = self._locks.setdefault(ref.key, asyncio.Lock())
        async with lock:
            saved = await asyncio.to_thread(self._store.load, ref.key)
            if saved is not None and self._is_usable(saved, refresh=refresh):
                return await self._respond(ref, saved, cached=True)
            return await self._analyse_now(ref, saved)

    def _is_usable(self, report: AnalysisReport, *, refresh: bool) -> bool:
        age = self._clock() - report.generated_at
        if refresh:
            # Repeated refreshes would spend the shared rate limit for nothing.
            return age < self._settings.min_refresh_interval
        if any(gap.temporary for gap in report.data_gaps):
            return age < self._settings.partial_cache_ttl
        return age < self._settings.cache_ttl

    async def _analyse_now(
        self, ref: RepositoryRef, saved: AnalysisReport | None
    ) -> AnalysisResponse:
        logger.info("Analysing %s", ref.full_name)
        now = self._clock()
        try:
            collected = await self._collector.collect(ref, now=now)
        except (RepositoryNotFound, RepositoryBlocked):
            # It may have become private, so forget what was saved.
            await asyncio.to_thread(self._store.delete, ref.key)
            raise
        except (GitHubRateLimited, GitHubUnavailable) as error:
            if saved is None:
                raise
            return await self._respond(ref, saved, cached=True, stale_reason=error.message)
        report = build_report(collected.snapshot, now=now, rate_limit=collected.rate_limit)
        await asyncio.to_thread(self._store.save, ref.key, report)
        if (record := record_of(report)) is not None:
            await asyncio.to_thread(self._store.record, ref.key, record)
        return await self._respond(ref, report, cached=False)

    async def _respond(
        self,
        ref: RepositoryRef,
        report: AnalysisReport,
        *,
        cached: bool,
        stale_reason: str | None = None,
    ) -> AnalysisResponse:
        # The history travels with a report, so it is never shown for a repository that
        # has since become private.
        records = await asyncio.to_thread(self._store.history, ref.key)
        return AnalysisResponse(
            report=report, history=timeline(records), cached=cached, stale_reason=stale_reason
        )
