"""Maintenance, issues, contributors and community."""

from datetime import date, timedelta

import pytest

from app.analysis.maintenance import active_periods
from tests.conftest import check, score
from tests.fake_github import BASE, NOW, commit, issue, pull, stamp, user, weeks


def more_pages(github, path: str) -> None:
    github.headers[path] = {"link": f'<https://api.github.com{path}?page=2>; rel="next"'}


# Issues


def test_open_issue_count_excludes_pull_requests(analyse) -> None:
    repository = analyse().repository
    assert repository.open_pull_requests == 2
    assert repository.open_issues == 6


def test_issue_findings(analyse) -> None:
    maintenance = analyse().maintenance
    assert [i.number for i in maintenance.long_standing.examples] == [13]
    assert [i.number for i in maintenance.unanswered.examples] == [11], "12 is only 3 days old"
    assert not maintenance.unanswered.is_minimum
    assert maintenance.closed_sample_size == 10
    assert maintenance.median_days_to_close == 15.5


def test_neglected_issues_score_zero(github, analyse) -> None:
    github.issues = [issue(n, 500 + n, updated=400, comments=0) for n in range(10)]
    report = analyse()
    assert score(report, "issues") == 0
    assert report.maintenance.median_days_to_close is None


def test_few_issues_are_not_scored(github, analyse) -> None:
    github.issues = [issue(1, 100)]
    report = analyse()
    assert score(report, "issues") is None
    assert "Only 1 issue" in check(report, "resolution").detail


def test_disabled_issues_are_not_applicable(github, analyse) -> None:
    github.routes[BASE]["has_issues"] = False
    report = analyse()
    assert score(report, "issues") is None
    assert check(report, "resolution").status == "not_applicable"
    assert report.repository.open_issues is None
    assert report.maintenance.unanswered.count is None


def test_capped_old_issues_are_a_minimum(github, analyse) -> None:
    github.issues = [issue(n, 500 + n, updated=400) for n in range(99)]
    more_pages(github, f"{BASE}/issues")
    github.fail("/search/issues", 422)
    report = analyse()
    assert check(report, "long_standing").status == "unknown"
    assert report.maintenance.long_standing.is_minimum
    assert report.maintenance.long_standing.count == 99


def test_capped_page_that_reaches_new_issues_is_exact(github, analyse) -> None:
    github.routes[BASE]["open_issues_count"] = 202
    more_pages(github, f"{BASE}/issues")
    report = analyse()
    assert check(report, "long_standing").detail.startswith("1 of 200 open issues")
    assert not report.maintenance.long_standing.is_minimum


# Busy repositories, whose latest 100 items are all only days old


def test_busy_repository_is_judged_on_older_issues(github, analyse) -> None:
    github.issues = [issue(n, n / 50, comments=0) for n in range(1, 101)]
    github.issues += [issue(n, 31 + n / 50, closed=20) for n in range(101, 181)]
    github.issues += [issue(n, 31 + n / 50, comments=0) for n in range(181, 201)]
    more_pages(github, f"{BASE}/issues")
    report = analyse()
    assert check(report, "resolution").detail.startswith("80 of 100 sampled issues")
    assert check(report, "response").detail.startswith("20 of 100 sampled issues")
    assert report.maintenance.closed_sample_size == 80
    assert report.maintenance.unanswered.is_minimum


def test_busy_repository_is_judged_on_older_pull_requests(github, analyse) -> None:
    github.pulls = [pull(n, n / 50, state="open") for n in range(1, 101)]
    github.pulls += [pull(n, 20 + n / 50) for n in range(101, 161)]
    more_pages(github, f"{BASE}/pulls")
    detail = check(analyse(), "pull_resolution").detail
    assert detail.startswith("60 of 60 sampled pull requests")
    assert detail.endswith("60 of them merged.")


def test_many_old_issues_are_counted_exactly(github, analyse) -> None:
    github.issues = [issue(n, 500 + n, updated=400) for n in range(150)]
    github.issues += [issue(n, 10) for n in range(150, 200)]
    github.routes[BASE]["open_issues_count"] = 202
    more_pages(github, f"{BASE}/issues")
    report = analyse()
    assert check(report, "long_standing").detail.startswith("150 of 200 open issues")
    assert report.maintenance.long_standing.count == 150
    assert not report.maintenance.long_standing.is_minimum
    assert len(report.maintenance.long_standing.examples) == 10


def test_quiet_repository_is_not_searched(github, analyse) -> None:
    analyse()
    assert not [r for r in github.requests if r.url.path == "/search/issues"]


def test_search_limit_is_a_temporary_gap_not_a_failure(github, analyse) -> None:
    github.issues = [issue(n, n / 50) for n in range(1, 101)]
    more_pages(github, f"{BASE}/issues")
    github.fail("/search/issues", 403, "API rate limit exceeded")
    report = analyse()
    assert check(report, "resolution").status == "unknown"
    assert "search limit" in check(report, "resolution").detail
    assert [g.temporary for g in report.data_gaps if g.section == "Older issues"] == [True]
    assert report.overall.score is not None


# Maintenance


@pytest.mark.parametrize(("days", "points"), [(1, 30), (31, 22.5), (91, 15), (181, 7.5), (366, 0)])
def test_latest_commit_steps(github, analyse, days: int, points: float) -> None:
    github.routes[f"{BASE}/commits"] = [commit("ana", days)]
    assert check(analyse(), "last_commit").points == points


def test_active_periods_count_back_from_the_latest_week() -> None:
    old = timedelta(days=1000)
    assert active_periods((0,) * 51 + (1,), old) == (1, 13)
    assert active_periods((1,) * 52, old) == (13, 13)
    assert active_periods((1, 0, 0, 0, 0), old) == (1, 2)


def test_periods_before_the_repository_existed_are_left_out() -> None:
    recent = (0,) * 36 + (1,) * 16
    assert active_periods(recent, timedelta(weeks=16)) == (4, 4)
    assert active_periods((1,) * 52, timedelta(days=1)) == (13, 13), "imported history counts"


def test_new_repository_is_not_judged_on_time_before_it_existed(github, analyse) -> None:
    github.routes[BASE]["created_at"] = stamp(10)
    github.routes[f"{BASE}/stats/participation"] = {"all": [0] * 52}
    github.routes[f"{BASE}/stats/contributors"] = [{"author": user("ana"), "weeks": weeks(False)}]
    report = analyse()
    assert check(report, "commit_rhythm").status == "unknown"
    assert check(report, "sustained").status == "unknown"
    advice = {r.id for r in report.recommendations}
    assert not advice & {"commit_rhythm", "sustained"}


def test_young_repository_is_judged_on_its_own_months(github, analyse) -> None:
    github.routes[BASE]["created_at"] = stamp(135)  # 31 January 2026
    github.routes[f"{BASE}/stats/contributors"] = [
        {"author": user(name), "weeks": weeks(True)[-20:]} for name in ("ana", "ben")
    ]
    assert check(analyse(), "sustained").detail.startswith("4 of the last 4 full months")


def test_open_pull_requests_lower_the_score(github, analyse) -> None:
    github.pulls = [pull(n, 60, state="open") for n in range(10)]
    assert check(analyse(), "pull_resolution").status == "fail"


def test_projects_without_releases_are_not_penalised(github, analyse) -> None:
    github.routes[f"{BASE}/releases"] = []
    report = analyse()
    assert check(report, "release").status == "not_applicable"
    assert score(report, "maintenance") == 100


def test_review_activity_leaves_out_bots_and_old_comments(github, analyse) -> None:
    github.routes[f"{BASE}/pulls/comments"].append(
        {"user": user("old"), "pull_request_url": "x", "created_at": "2020-01-01T00:00:00Z"}
    )
    reviews = analyse().maintenance.reviews
    assert (reviews.comments, reviews.reviewers, reviews.pull_requests) == (3, 2, 3)


def test_quiet_repository_is_described_not_judged(github, analyse) -> None:
    github.routes[f"{BASE}/commits"] = [commit("ana", 800)]
    github.routes[f"{BASE}/releases"] = []
    github.routes[f"{BASE}/pulls/comments"] = []
    maintenance = analyse().maintenance
    text = " ".join(maintenance.observations)
    assert "This data cannot tell which" in text
    assert "other branches" in text
    assert "abandoned" not in text


def test_archived_repository(github, analyse) -> None:
    github.routes[BASE]["archived"] = True
    github.set_tree([])
    report = analyse()
    assert check(report, "not_archived").status == "fail"
    assert [r.id for r in report.recommendations] == ["not_archived"]


# Contributors


def test_distribution_leaves_out_bots(analyse) -> None:
    contributors = analyse().contributors
    assert [(c.login, c.share) for c in contributors.top_contributors] == [
        ("ana", 0.5),
        ("ben", 0.3),
        ("cho", 0.2),
    ]
    assert contributors.other_contributions == 0


def test_automation_listed_as_a_user_is_left_out(github, analyse) -> None:
    github.routes[f"{BASE}/contributors"].append({**user("claude"), "contributions": 90})
    github.routes[f"{BASE}/commits"].append(commit("claude", 1))
    contributors = analyse().contributors
    assert [c.login for c in contributors.top_contributors] == ["ana", "ben", "cho"]
    assert contributors.recent_authors == 5


def test_long_tail_is_grouped(github, analyse) -> None:
    github.routes[f"{BASE}/contributors"] = [
        {**user(f"u{n}"), "contributions": 10} for n in range(12)
    ]
    contributors = analyse().contributors
    assert len(contributors.top_contributors) == 8
    assert contributors.other_contributions == 40


def test_recent_authors(analyse) -> None:
    contributors = analyse().contributors
    assert contributors.recent_authors == 5, "four accounts and one Git name, without the bot"
    assert not contributors.recent_authors_is_minimum


def test_recent_authors_can_be_a_minimum(github, analyse) -> None:
    github.routes[f"{BASE}/commits"] = [commit("ana", 1)] * 100
    github.routes[f"{BASE}/stats/contributors"] = []
    more_pages(github, f"{BASE}/commits")
    report = analyse()
    assert report.contributors.recent_authors_is_minimum
    assert check(report, "recent_authors").status == "unknown"


def test_statistics_complete_the_recent_authors(github, analyse) -> None:
    github.routes[f"{BASE}/commits"] = [commit("ana", 1)] * 100
    more_pages(github, f"{BASE}/commits")
    report = analyse()
    assert check(report, "recent_authors").detail.startswith("2 people committed")
    assert not report.contributors.recent_authors_is_minimum


def test_solo_project(github, analyse) -> None:
    github.routes[f"{BASE}/contributors"] = [{**user("ana"), "contributions": 9}]
    github.routes[f"{BASE}/commits"] = [commit("ana", 1)]
    github.routes[f"{BASE}/stats/contributors"] = [{"author": user("ana"), "weeks": weeks(True)}]
    report = analyse()
    assert score(report, "contributors") == 9
    assert check(report, "concentration").detail == "ana made 100% of the commits by everyone."


def test_monthly_trend_covers_twelve_full_months(analyse) -> None:
    trend = analyse().contributors.active_contributors
    assert [p.start for p in (trend[0], trend[-1])] == [date(2025, 6, 1), date(2026, 5, 1)]
    assert len(trend) == 12
    assert {p.value for p in trend} == {2}


def test_weekly_commits_end_this_week(analyse) -> None:
    weekly = analyse().contributors.weekly_commits
    assert len(weekly) == 52
    assert weekly[-1].start == NOW.date() - timedelta(days=6)


def test_activity_by_month(analyse) -> None:
    series = analyse().contributors.issues
    assert (series.unit, series.complete, len(series.points)) == ("month", True, 12)
    assert series.points[-1].start == date(2026, 6, 1)
    # Issue 13 was opened before the twelve months shown.
    assert sum(p.opened for p in series.points) == 15
    assert sum(p.closed for p in series.points) == 10


def test_busy_repository_uses_shorter_periods(github, analyse) -> None:
    github.pulls = [pull(n, n / 10) for n in range(100)]
    more_pages(github, f"{BASE}/pulls")
    series = analyse().contributors.pull_requests
    assert (series.unit, series.complete) == ("day", False)
    first = min(p["created_at"] for p in github.pulls)[:10]
    assert series.points[0].start > date.fromisoformat(first), "the cut-off day is dropped"
    assert series.points[-1].start == NOW.date()


def test_community_counts_people_from_outside(github, analyse) -> None:
    github.pulls = [
        pull(1, 20, author="insider", author_association="MEMBER"),
        pull(2, 20, author="dependabot[bot]"),
        pull(3, 20, author="guest"),
        pull(4, 20, author="guest"),
    ]
    assert check(analyse(), "external_pulls").points == 5
