"""Saving and loading reports."""

import logging
from datetime import timedelta
from typing import Protocol

from pydantic import ValidationError
from sqlalchemy import create_engine, delete
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Base, SavedReport
from app.schemas import REPORT_VERSION, AnalysisReport

logger = logging.getLogger(__name__)

RETENTION = timedelta(days=30)


class ReportStore(Protocol):
    """Keeps one report per repository. Calls may block, so run them in a thread."""

    def load(self, key: str) -> AnalysisReport | None: ...

    def save(self, key: str, report: AnalysisReport) -> None: ...

    def delete(self, key: str) -> None: ...

    def close(self) -> None: ...


class SqlReportStore:
    """Stores reports through SQLAlchemy, in SQLite or PostgreSQL.

    Saved reports are only a cache. A database error is logged and the analysis goes on.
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

    def delete(self, key: str) -> None:
        try:
            with self._sessions.begin() as session:
                row = session.get(SavedReport, key)
                if row is not None:
                    session.delete(row)
        except SQLAlchemyError:
            logger.exception("Could not delete the saved report for %s", key)

    def close(self) -> None:
        self._engine.dispose()
