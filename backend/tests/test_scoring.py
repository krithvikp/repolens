import pytest

from app.analysis.methodology import INDICATORS
from app.analysis.recommendations import ADVICE
from app.analysis.scoring import (
    IndicatorBuilder,
    falling,
    overall_score,
    rising,
    score_checks,
)
from app.schemas import Check, Indicator
from tests.conftest import score
from tests.fake_github import BASE


def make(points: float | None, maximum: float = 50, status: str = "unknown") -> Check:
    return Check(
        id="x",
        label="X",
        status="pass" if points is not None else status,
        points=points,
        max_points=maximum,
        detail="",
    )


def indicator(value: int | None, weight: int = 50) -> Indicator:
    return Indicator(
        id="x", label="X", score=value, coverage=1, weight=weight, checks=[], limitations=[]
    )


def test_methodology_is_consistent() -> None:
    for rule in INDICATORS.values():
        assert sum(c.max_points for c in rule.checks.values()) == 100, rule.id
        assert rule.limitations
    assert sum(rule.weight for rule in INDICATORS.values()) == 100
    assert {c for rule in INDICATORS.values() for c in rule.checks} == set(ADVICE)


def test_unknown_checks_are_left_out() -> None:
    assert score_checks([make(50), make(None)]) == (100, 0.5)


def test_no_score_below_half_coverage() -> None:
    assert score_checks([make(40, 40), make(None, 60)]) == (None, 0.4)


def test_not_applicable_checks_do_not_reduce_coverage() -> None:
    assert score_checks([make(20, 40), make(None, 60, "not_applicable")]) == (50, 1.0)
    assert score_checks([make(None, 60, "not_applicable")]) == (None, 0.0)


def test_overall_is_a_weighted_mean_of_known_scores() -> None:
    result = overall_score([indicator(100, 30), indicator(40, 30), indicator(None, 40)])
    assert (result.score, result.scored_indicators, result.total_indicators) == (70, 2, 3)


def test_no_overall_when_most_is_unknown() -> None:
    assert overall_score([indicator(100, 40), indicator(None, 60)]).score is None
    assert overall_score([]).score is None


@pytest.mark.parametrize(("value", "expected"), [(0, 1), (0.1, 1), (0.3, 0.5), (0.5, 0), (0.9, 0)])
def test_falling(value: float, expected: float) -> None:
    assert falling(value, full=0.1, zero=0.5) == pytest.approx(expected)


def test_rising() -> None:
    assert [rising(v, zero=10, full=20) for v in (5, 15, 30)] == [0, 0.5, 1]


def test_builder_rejects_undocumented_or_missing_checks() -> None:
    with pytest.raises(KeyError):
        IndicatorBuilder("licence").graded("invented", 1, "")
    with pytest.raises(ValueError, match="do not match"):
        IndicatorBuilder("licence").build()


def test_healthy_repository(analyse) -> None:
    report = analyse()
    assert report.overall.score is not None
    assert report.overall.score >= 90
    assert report.overall.scored_indicators == 8
    assert report.data_gaps == []


def test_everything_unavailable_gives_no_invented_scores(github, analyse) -> None:
    for path in list(github.routes):
        if path != BASE:
            github.fail(path, 500)
    github.fail(f"{BASE}/issues", 500)
    github.fail(f"{BASE}/pulls", 500)
    report = analyse()
    known = {i.id for i in report.indicators if i.score is not None}
    assert known == {"licence"}, "GitHub reports the licence with the repository itself"
    assert report.overall.score is None
    assert len(report.data_gaps) == 13
    assert report.repository.open_issues is None
    assert report.contributors.issues is None


def test_licence_without_a_standard_match(github, analyse) -> None:
    github.routes[BASE]["license"] = {"name": "Other", "spdx_id": "NOASSERTION"}
    report = analyse()
    assert report.repository.licence.spdx_id is None
    assert score(report, "licence") == 75


def test_no_licence(github, analyse) -> None:
    github.routes[BASE]["license"] = None
    github.set_tree(["README.md"])
    github.routes[f"{BASE}/readme"] = github.readme("# Widget")
    report = analyse()
    assert score(report, "licence") == 0
    top = report.recommendations[0]
    assert (top.id, top.priority) == ("licence_file", "high")
