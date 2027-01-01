"""The SQLAlchemy store. Set TEST_DATABASE_URL to run against PostgreSQL too."""

import os
from collections.abc import Iterator
from datetime import timedelta

import pytest

from app.db.models import SavedReport
from app.db.store import SqlReportStore
from app.schemas import REPORT_VERSION


@pytest.fixture(params=["sqlite", "configured"])
def store(request, tmp_path) -> Iterator[SqlReportStore]:
    url = f"sqlite:///{tmp_path}/test.db"
    if request.param == "configured":
        url = os.environ.get("TEST_DATABASE_URL", "")
        if not url:
            pytest.skip("TEST_DATABASE_URL is not set")
    result = SqlReportStore(url)
    yield result
    result.delete("acme/widget")
    result.close()


def test_round_trip(store, analyse) -> None:
    report = analyse()
    assert store.load("acme/widget") is None
    store.save("acme/widget", report)
    assert store.load("acme/widget") == report


def test_saving_again_replaces_the_report(store, analyse) -> None:
    report = analyse()
    store.save("acme/widget", report)
    newer = report.model_copy(update={"data_gaps": []})
    store.save("acme/widget", newer)
    assert store.load("acme/widget") == newer


def test_expired_reports_are_removed(store, analyse) -> None:
    report = analyse()
    old = report.model_copy(update={"generated_at": report.generated_at - timedelta(days=31)})
    store.save("acme/widget", old)
    store.save("acme/other", report)
    assert store.load("acme/widget") is None
    assert store.load("acme/other") == report
    store.delete("acme/other")


def test_delete(store, analyse) -> None:
    store.save("acme/widget", analyse())
    store.delete("acme/widget")
    store.delete("acme/widget")
    assert store.load("acme/widget") is None


@pytest.mark.parametrize("change", [{"report_version": REPORT_VERSION - 1}, {"payload": {}}])
def test_ignores_outdated_or_damaged_reports(store, analyse, change) -> None:
    store.save("acme/widget", analyse())
    with store._sessions.begin() as session:
        row = session.get(SavedReport, "acme/widget")
        for name, value in change.items():
            setattr(row, name, value)
    assert store.load("acme/widget") is None


def test_database_errors_do_not_stop_an_analysis(store, analyse) -> None:
    SavedReport.__table__.drop(store._engine)
    try:
        store.save("acme/widget", analyse())
        assert store.load("acme/widget") is None
    finally:
        SavedReport.__table__.create(store._engine)
