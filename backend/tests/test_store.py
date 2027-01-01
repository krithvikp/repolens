"""The SQLAlchemy store. Set TEST_DATABASE_URL to run against PostgreSQL too."""

import os
from collections.abc import Iterator
from datetime import timedelta

import pytest

from app.analysis.history import record_of
from app.db.models import SavedReport, SavedScore
from app.db.store import SqlReportStore
from app.schemas import REPORT_VERSION, ScoreRecord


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


def scored(analyse, days: int, score: int) -> ScoreRecord:
    """A record some days after the first, whose only check is worth its score."""
    record = record_of(analyse())
    return record.model_copy(
        update={
            "generated_at": record.generated_at + timedelta(days=days),
            "score": score,
            "checks": [record.checks[0].model_copy(update={"points": score})],
        }
    )


def test_history_keeps_the_ends_of_unchanged_stretches(store, analyse) -> None:
    for days, score in enumerate([50, 50, 50, 50, 60, 50]):
        store.record("acme/widget", scored(analyse, days, score))
    history = store.history("acme/widget")
    start = history[0].generated_at
    assert [((r.generated_at - start).days, r.score) for r in history] == [
        (0, 50),
        (3, 50),
        (4, 60),
        (5, 50),
    ]
    assert store.history("acme/other") == []


def test_old_scores_are_removed(store, analyse) -> None:
    store.record("acme/widget", scored(analyse, 0, 50))
    store.record("acme/widget", scored(analyse, 366, 60))
    assert [r.score for r in store.history("acme/widget")] == [60]


def test_scores_under_other_rules_are_left_out(store, analyse) -> None:
    store.record("acme/widget", scored(analyse, 0, 50))
    with store._sessions.begin() as session:
        session.query(SavedScore).update({"report_version": REPORT_VERSION - 1})
    assert store.history("acme/widget") == []


def test_delete_forgets_the_history(store, analyse) -> None:
    store.record("acme/widget", scored(analyse, 0, 50))
    store.delete("acme/widget")
    assert store.history("acme/widget") == []


def test_database_errors_do_not_stop_an_analysis(store, analyse) -> None:
    SavedReport.__table__.drop(store._engine)
    try:
        store.save("acme/widget", analyse())
        assert store.load("acme/widget") is None
    finally:
        SavedReport.__table__.create(store._engine)
