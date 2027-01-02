"""Contributor activity and community participation."""

from collections import Counter, defaultdict
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta

from app.analysis import files as patterns
from app.analysis.documentation import FileFinder, check_file
from app.analysis.maintenance import review_activity
from app.analysis.scoring import IndicatorBuilder, falling
from app.analysis.text import percent, plural
from app.github.models import (
    Contributor,
    ContributorWeeks,
    Fetched,
    Issue,
    Page,
    PullRequest,
    RepositorySnapshot,
)
from app.schemas import (
    ActivitySeries,
    BucketUnit,
    ContributorAnalytics,
    ContributorShare,
    Indicator,
    OpenedClosedPoint,
    TrendPoint,
)

AUTHOR_WINDOW = timedelta(days=90)
SHOWN_CONTRIBUTORS = 8
TREND_MONTHS = 12
MINIMUM_MONTHS = 3
STATISTICS_LIMIT = 100


def people(contributors: Sequence[Contributor]) -> list[Contributor]:
    return sorted((c for c in contributors if not c.is_bot), key=lambda c: -c.contributions)


def recent_authors(snapshot: RepositorySnapshot, now: datetime) -> tuple[int | None, bool]:
    """Distinct human commit authors in 90 days, and whether that is only a minimum."""
    page = snapshot.commits.value
    if page is None:
        return None, False
    start = now - AUTHOR_WINDOW
    authors = {c.author for c in page.items if c.committed_at >= start and not c.is_bot}
    oldest = min((c.committed_at for c in page.items), default=now)
    if not page.capped or oldest < start:
        return len(authors), False
    # There are more commits than one page holds. The statistics cover the 100 most active.
    statistics = snapshot.contributor_weeks.value
    if not statistics:
        return len(authors), True
    for entry in statistics:
        if not entry.is_bot and any(count and week >= start for week, count in entry.weeks):
            authors.add(entry.login)
    return len(authors), len(statistics) >= STATISTICS_LIMIT


def month_starts(now: datetime, count: int) -> list[date]:
    """First days of the last ``count`` full months, oldest first."""
    months = now.year * 12 + now.month - 1
    return [date(m // 12, m % 12 + 1, 1) for m in range(months - count, months)]


def active_by_month(entries: Sequence[ContributorWeeks], now: datetime) -> list[TrendPoint]:
    """Distinct human committers per month. A week belongs to the month it starts in."""
    active: defaultdict[date, set[str]] = defaultdict(set)
    for entry in entries:
        if not entry.is_bot:
            for week, commits in entry.weeks:
                if commits:
                    active[week.date().replace(day=1)].add(entry.login)
    return [TrendPoint(start=m, value=len(active[m])) for m in month_starts(now, TREND_MONTHS)]


def months_in_existence(months: Sequence[TrendPoint], created: datetime) -> list[TrendPoint]:
    """Drop months that ended, or were under way, when the repository was created.

    Months with commits stay, as an imported repository has an earlier history.
    """
    born = created.astimezone(UTC).date()
    first = next(
        (n for n, month in enumerate(months) if month.value or month.start >= born), len(months)
    )
    return list(months[first:])


def analyse_contributors(snapshot: RepositorySnapshot, now: datetime) -> Indicator:
    builder = IndicatorBuilder("contributors")

    authors, is_minimum = recent_authors(snapshot, now)
    if authors is None:
        builder.unknown("recent_authors", snapshot.commits.why)
    elif is_minimum and authors < 5:
        builder.unknown(
            "recent_authors",
            f"At least {plural(authors, 'person', 'people')} committed in the last 90 days, but "
            "there are more commits than RepoLens reads.",
        )
    else:
        builder.graded(
            "recent_authors",
            {0: 0.0, 1: 0.25, 2: 0.5, 3: 0.75, 4: 0.75}.get(authors, 1.0),
            f"{'At least ' if is_minimum else ''}{plural(authors, 'person', 'people')} committed "
            "in the last 90 days.",
        )

    listed = snapshot.contributors
    humans = people(listed.value.items) if listed.value else []
    if humans:
        share = humans[0].contributions / sum(c.contributions for c in humans)
        scope = "the top 100 contributors" if listed.value and listed.value.capped else "everyone"
        builder.graded(
            "concentration",
            falling(share, full=0.5, zero=0.95),
            f"{humans[0].login} made {percent(share)} of the commits by {scope}.",
        )
    else:
        builder.unknown(
            "concentration",
            "GitHub lists no human contributors." if listed.value else listed.why,
        )

    weeks = snapshot.contributor_weeks
    if weeks.value:
        months = months_in_existence(
            active_by_month(weeks.value, now), snapshot.repository.created_at
        )
        shared = sum(m.value >= 2 for m in months)
        if len(months) < MINIMUM_MONTHS:
            builder.unknown(
                "sustained",
                f"The repository is too new to judge. At least {MINIMUM_MONTHS} full months are "
                "needed.",
            )
        else:
            builder.graded(
                "sustained",
                shared / len(months),
                f"{shared} of the last {len(months)} full months had two or more active "
                "contributors.",
            )
    else:
        builder.unknown(
            "sustained",
            "GitHub has no contributor statistics for this repository."
            if weeks.value is not None
            else weeks.why,
        )
    return builder.build()


def analyse_community(snapshot: RepositorySnapshot) -> Indicator:
    builder = IndicatorBuilder("community")
    finder = FileFinder(snapshot)
    profile = snapshot.community.value
    check_file(
        builder,
        "issue_templates",
        finder.find(patterns.ISSUE_TEMPLATE),
        missing="No issue template was found.",
        inherited=profile is not None and profile.issue_template,
    )
    check_file(
        builder,
        "pull_template",
        finder.find(patterns.PULL_TEMPLATE),
        missing="No pull request template was found.",
        inherited=profile is not None and profile.pull_request_template,
    )
    _check_outsiders(builder, "external_pulls", snapshot.recent_pulls, "pull request", full=5)
    if snapshot.repository.has_issues:
        _check_outsiders(builder, "external_issues", snapshot.recent_issues, "issue", full=10)
    else:
        builder.not_applicable(
            "external_issues", "GitHub issues are turned off for this repository."
        )

    reviews = review_activity(snapshot)
    if reviews is None:
        builder.unknown("reviewers", snapshot.review_comments.why)
    else:
        builder.graded(
            "reviewers",
            min(reviews.reviewers, 2) / 2,
            f"{plural(reviews.reviewers, 'person', 'people')} left line comments on pull requests "
            f"in the last {reviews.window_days} days.",
        )
    return builder.build()


def _check_outsiders(
    builder: IndicatorBuilder,
    check_id: str,
    page: Fetched[Page[Issue]] | Fetched[Page[PullRequest]],
    noun: str,
    *,
    full: int,
) -> None:
    if page.value is None:
        builder.unknown(check_id, page.why)
        return
    items = page.value.items
    outsiders = {i.author for i in items if i.is_external and not i.is_bot}
    builder.graded(
        check_id,
        min(len(outsiders), full) / full,
        f"{plural(len(outsiders), 'person', 'people')} from outside the team opened the sampled "
        f"{noun}s ({len(items)} read).",
    )


def contributor_analytics(snapshot: RepositorySnapshot, now: datetime) -> ContributorAnalytics:
    listed = snapshot.contributors.value
    humans = people(listed.items) if listed else []
    total = sum(c.contributions for c in humans)
    shown = humans[:SHOWN_CONTRIBUTORS]
    authors, is_minimum = recent_authors(snapshot, now)
    weeks = snapshot.contributor_weeks.value
    if listed is None:
        note = snapshot.contributors.why
    elif listed.capped:
        note = "Shares are of commits by the top 100 contributors. Bots are left out."
    else:
        note = "Shares are of commits by all listed contributors. Bots are left out."
    return ContributorAnalytics(
        top_contributors=[
            ContributorShare(
                login=c.login,
                url=c.url,
                contributions=c.contributions,
                share=round(c.contributions / total, 4),
            )
            for c in shown
        ],
        other_contributions=total - sum(c.contributions for c in shown),
        distribution_note=note,
        weekly_commits=_weekly_points(snapshot.weekly_commits.value, now),
        active_contributors=active_by_month(weeks, now) if weeks else None,
        recent_authors=authors,
        recent_authors_is_minimum=is_minimum,
        pull_requests=activity_series(snapshot.recent_pulls.value, now),
        issues=activity_series(snapshot.recent_issues.value, now)
        if snapshot.repository.has_issues
        else None,
    )


def _weekly_points(weekly: tuple[int, ...] | None, now: datetime) -> list[TrendPoint] | None:
    """GitHub's weeks are rolling: the last one ends today."""
    if not weekly:
        return None
    today = now.date()
    return [
        TrendPoint(start=today - timedelta(days=7 * (len(weekly) - i) - 1), value=count)
        for i, count in enumerate(weekly)
    ]


def activity_series(
    page: Page[Issue] | Page[PullRequest] | None, now: datetime
) -> ActivitySeries | None:
    """Group items by opening date, only over time the sample fully covers.

    Busy repositories open 100 items in days, so the period size follows the span of
    the sample. Its first, possibly cut-off period is dropped.
    """
    if page is None:
        return None
    today = now.date()
    earliest = month_starts(now, TREND_MONTHS - 1)[0]
    unit: BucketUnit = "month"
    if page.capped and page.items:
        first = min(i.created_at for i in page.items).astimezone(UTC).date()
        span = (today - first).days
        unit = "day" if span <= 21 else "week" if span <= 150 else "month"
        earliest = max(earliest, _next_bucket(_bucket(first, unit), unit))

    opened: Counter[date] = Counter()
    closed: Counter[date] = Counter()
    for item in page.items:
        start = _bucket(item.created_at.astimezone(UTC).date(), unit)
        opened[start] += 1
        closed[start] += not item.is_open

    points = []
    bucket = _bucket(earliest, unit)
    while bucket <= today:
        points.append(OpenedClosedPoint(start=bucket, opened=opened[bucket], closed=closed[bucket]))
        bucket = _next_bucket(bucket, unit)
    return ActivitySeries(
        unit=unit, sample_size=len(page.items), complete=not page.capped, points=points
    )


def _bucket(day: date, unit: BucketUnit) -> date:
    if unit == "day":
        return day
    if unit == "week":
        return day - timedelta(days=day.weekday())
    return day.replace(day=1)


def _next_bucket(bucket: date, unit: BucketUnit) -> date:
    if unit == "month":
        return (bucket + timedelta(days=32)).replace(day=1)
    return bucket + timedelta(days=1 if unit == "day" else 7)
