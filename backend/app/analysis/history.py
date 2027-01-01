"""How a repository's score changed, and which checks changed it. Pure, like the engine."""

from collections.abc import Sequence

from app.analysis.methodology import INDICATORS
from app.schemas import AnalysisReport, CheckChange, HistoryPoint, RecordedCheck, ScoreRecord


def record_of(report: AnalysisReport) -> ScoreRecord | None:
    """The part of a report worth keeping, or None if temporary gaps distort its score."""
    if any(gap.temporary for gap in report.data_gaps):
        return None
    return ScoreRecord(
        generated_at=report.generated_at,
        score=report.overall.score,
        checks=[
            RecordedCheck(indicator=indicator.id, **check.model_dump())
            for indicator in report.indicators
            for check in indicator.checks
        ],
    )


def same_result(a: ScoreRecord, b: ScoreRecord) -> bool:
    """Whether two records agree on every check. Wording such as "3 days ago" may differ."""
    return _results(a) == _results(b)


def _results(record: ScoreRecord) -> dict[str, tuple[str, float | None]]:
    return {c.id: (c.status, c.points) for c in record.checks}


def timeline(records: Sequence[ScoreRecord]) -> list[HistoryPoint]:
    """Scores oldest first, each with the checks that changed since the one before."""
    return [
        HistoryPoint(
            generated_at=record.generated_at,
            score=record.score,
            changes=_changes(records[n - 1], record) if n else [],
        )
        for n, record in enumerate(records)
    ]


def _changes(before: ScoreRecord, after: ScoreRecord) -> list[CheckChange]:
    """Changed checks, those that count most towards the overall score first."""
    earlier = {c.id: c for c in before.checks}
    changes = [
        CheckChange(
            id=check.id,
            label=check.label,
            indicator=INDICATORS[check.indicator].label,
            before=old.points,
            after=check.points,
            max_points=check.max_points,
            detail=check.detail,
        )
        for check in after.checks
        if (old := earlier.get(check.id)) is not None and old.points != check.points
    ]
    weights = {c.id: INDICATORS[c.indicator].weight for c in after.checks}

    def effect(change: CheckChange) -> float:
        if change.before is None or change.after is None:
            return 0
        return abs(change.after - change.before) * weights[change.id]

    return sorted(changes, key=effect, reverse=True)
