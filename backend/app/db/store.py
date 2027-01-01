"""Saving and loading reports."""

import logging
from collections.abc import Sequence
from datetime import timedelta
from typing import Protocol

from pydantic import ValidationError
from sqlalchemy import create_engine, delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.analysis.history import same_result
from app.db.models import Base, SavedReport, SavedScore
from app.schemas import REPORT_VERSION, AnalysisReport, ScoreRecord

logger = logging.getLogger(__name__)

RETENTION = timedelta(days=30)
HISTORY_RETENTION = timedelta(days=365)
HISTORY_LENGTH = 100


class ReportStore(Protocol):
    """Keeps one report and a score history per repository.

    Calls may block, so run them in a thread.
    """

    def load(self, key: str) -> AnalysisReport | None: ...

    def save(self, key: str, report: AnalysisReport) -> None: ...

    def record(self, key: str, record: ScoreRecord) -> None: ...

    def history(self, key: str) -> list[ScoreRecord]: ...

    def delete(self, key: str) -> None: ...

    def close(self) -> None: ...


class SqlReportStore:
    """Stores reports through SQLAlchemy, in SQLite or PostgreSQL.

    An analysis does not depend on what is saved, so a database error is logged and the
    analysis goes on.
    """

    def __init__(self, database_url: str) -> None:
        self._engine = create_engine(database_url, pool_pre_ping=True)
        Base.metadata.create_all(self._engine)
        self._sessions: sessionmaker[Session] = sessionmaker(self._engine)

    def load(self, key: str) -> AnalysisReport | None:
        try:
            with self._sessions() as session:
                row = session.get(SavedReport, key)
                if row is None or row.report_version != REPORT_VERSION:
                    return None
                return AnalysisReport.model_validate(row.payload)
        except SQLAlchemyError:
            logger.exception("Could not load the saved report for %s", key)
        except ValidationError:
            logger.warning("Ignored an unreadable saved report for %s", key)
        return None

    def save(self, key: str, report: AnalysisReport) -> None:
        """Save a report, and remove reports that are past their retention time."""
        try:
            with self._sessions.begin() as session:
                expired = SavedReport.generated_at < report.generated_at - RETENTION
                session.execute(delete(SavedReport).where(expired))
                session.merge(
                    SavedReport(
                        repository=key,
                        report_version=report.report_version,
                        generated_at=report.generated_at,
                        payload=report.model_dump(mode="json"),
                    )
                )
        except SQLAlchemyError:
            logger.exception("Could not save the report for %s", key)

    def record(self, key: str, record: ScoreRecord) -> None:
        """Add a score to the history, and remove scores past their retention time.

        While nothing changes, only the first and last of the equal records are kept.
        """
        try:
            with self._sessions.begin() as session:
                expired = SavedScore.generated_at < record.generated_at - HISTORY_RETENTION
                session.execute(delete(SavedScore).where(expired))
                rows = self._latest_scores(session, key)
                unchanged = len(rows) >= 2 and all(
                    same_result(ScoreRecord.model_validate(row.payload), record) for row in rows[:2]
                )
                if unchanged:
                    rows[0].generated_at = record.generated_at
                    rows[0].payload = record.model_dump(mode="json")
                    return
                session.add(
                    SavedScore(
                        repository=key,
                        report_version=REPORT_VERSION,
                        generated_at=record.generated_at,
                        payload=record.model_dump(mode="json"),
                    )
                )
        except (SQLAlchemyError, ValidationError):
            logger.exception("Could not record the score for %s", key)

    def history(self, key: str) -> list[ScoreRecord]:
        """Scores under the current rules, oldest first. Others are not comparable."""
        try:
            with self._sessions() as session:
                rows = self._latest_scores(session, key)
                return [ScoreRecord.model_validate(row.payload) for row in reversed(rows)]
        except (SQLAlchemyError, ValidationError):
            logger.exception("Could not load the score history for %s", key)
        return []

    @staticmethod
    def _latest_scores(session: Session, key: str) -> Sequence[SavedScore]:
        return session.scalars(
            select(SavedScore)
            .where(SavedScore.repository == key, SavedScore.report_version == REPORT_VERSION)
            .order_by(SavedScore.generated_at.desc(), SavedScore.id.desc())
            .limit(HISTORY_LENGTH)
        ).all()

    def delete(self, key: str) -> None:
        """Forget everything about a repository."""
        try:
            with self._sessions.begin() as session:
                session.execute(delete(SavedReport).where(SavedReport.repository == key))
                session.execute(delete(SavedScore).where(SavedScore.repository == key))
        except SQLAlchemyError:
            logger.exception("Could not delete what was saved for %s", key)

    def close(self) -> None:
        self._engine.dispose()
