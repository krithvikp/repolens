"""Scoring primitives shared by every indicator.

An indicator is a list of checks worth points. A check that could not be assessed
is left out of the calculation instead of counting as zero, and an indicator with
less than half of its points assessed gets no score at all.
"""

from collections.abc import Sequence

from app.analysis.methodology import INDICATORS
from app.schemas import Check, CheckStatus, Indicator, OverallScore

MINIMUM_COVERAGE = 0.5
MINIMUM_SCORED_WEIGHT = 0.5


def falling(value: float, *, full: float, zero: float) -> float:
    """1.0 at or below ``full``, 0.0 at or above ``zero``, linear in between."""
    return min(1.0, max(0.0, (zero - value) / (zero - full)))


def rising(value: float, *, zero: float, full: float) -> float:
    """0.0 at or below ``zero``, 1.0 at or above ``full``, linear in between."""
    return min(1.0, max(0.0, (value - zero) / (full - zero)))


class IndicatorBuilder:
    """Collects check results for one indicator, using its documented methodology."""

    def __init__(self, indicator_id: str) -> None:
        self._method = INDICATORS[indicator_id]
        self._checks: list[Check] = []

    def graded(self, check_id: str, fraction: float, detail: str) -> None:
        """Award a fraction of the check's points."""
        status: CheckStatus = "pass" if fraction >= 1 else "fail" if fraction <= 0 else "partial"
        points = round(self._method.checks[check_id].max_points * fraction, 1)
        self._add(check_id, status, points, detail)

    def passed_if(self, check_id: str, condition: bool, yes: str, no: str) -> None:
        self.graded(check_id, 1.0 if condition else 0.0, yes if condition else no)

    def unknown(self, check_id: str, reason: str) -> None:
        self._add(check_id, "unknown", None, reason)

    def not_applicable(self, check_id: str, reason: str) -> None:
        self._add(check_id, "not_applicable", None, reason)

    def all_not_applicable(self, reason: str) -> None:
        for check_id in self._method.checks:
            self.not_applicable(check_id, reason)

    def _add(self, check_id: str, status: CheckStatus, points: float | None, detail: str) -> None:
        rule = self._method.checks[check_id]
        self._checks.append(
            Check(
                id=check_id,
                label=rule.label,
                status=status,
                points=points,
                max_points=rule.max_points,
                detail=detail,
            )
        )

    def build(self) -> Indicator:
        recorded = [check.id for check in self._checks]
        if sorted(recorded) != sorted(self._method.checks):
            raise ValueError(f"{self._method.id}: checks do not match the methodology: {recorded}")
        score, coverage = score_checks(self._checks)
        return Indicator(
            id=self._method.id,
            label=self._method.label,
            score=score,
            coverage=coverage,
            weight=self._method.weight,
            checks=self._checks,
            limitations=list(self._method.limitations),
        )


def score_checks(checks: Sequence[Check]) -> tuple[int | None, float]:
    """Return the score (0 to 100, or None) and the share of points assessed."""
    applicable = sum(c.max_points for c in checks if c.status != "not_applicable")
    assessed = sum(c.max_points for c in checks if c.points is not None)
    if applicable == 0:
        return None, 0.0
    coverage = assessed / applicable
    if coverage < MINIMUM_COVERAGE:
        return None, round(coverage, 2)
    earned = sum(c.points for c in checks if c.points is not None)
    return round(100 * earned / assessed), round(coverage, 2)


def overall_score(indicators: Sequence[Indicator]) -> OverallScore:
    """Weighted mean of the indicators that could be scored."""
    scored = [(i.score, i.weight) for i in indicators if i.score is not None]
    weight = sum(w for _, w in scored)
    enough = weight >= MINIMUM_SCORED_WEIGHT * sum(i.weight for i in indicators)
    return OverallScore(
        score=round(sum(s * w for s, w in scored) / weight) if weight and enough else None,
        scored_indicators=len(scored),
        total_indicators=len(indicators),
    )
