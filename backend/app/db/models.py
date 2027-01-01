"""Database tables."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class SavedReport(Base):
    """The latest report for a repository, stored as the JSON the API returns."""

    __tablename__ = "saved_reports"

    repository: Mapped[str] = mapped_column(String(150), primary_key=True)
    report_version: Mapped[int] = mapped_column(Integer)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
