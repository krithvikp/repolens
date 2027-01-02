"""Issue management: the scored indicator and the findings behind it."""

from datetime import datetime, timedelta
from statistics import median

from app.analysis.scoring import IndicatorBuilder, falling, rising
from app.analysis.text import percent, plural
from app.github.models import (
    LONG_STANDING_AGE,
    LONG_STANDING_QUIET,
    RESOLUTION_GRACE,
    Fetched,
    Issue,
    Page,
    PullRequest,
    RepositorySnapshot,
)
from app.schemas import Indicator, IssueFinding, IssueReference

MINIMUM_SAMPLE = 5
RESPONSE_GRACE = timedelta(days=14)
MAX_EXAMPLES = 10
NO_TRACKER = "GitHub issues are turned off for this repository."


def _too_few(count: int, noun: str) -> str:
    return f"Only {plural(count, noun)} to judge from. At least {MINIMUM_SAMPLE} are needed."


def combined[T: (Issue, PullRequest)](
    recent: Page[T], settled: Fetched[Page[T]] | None
) -> tuple[T, ...]:
    """The latest items, and the older ones that were read because those were too new."""
    unique: dict[int, T] = {i.number: i for i in recent.items}
    if settled and settled.value:
        unique.update((i.number, i) for i in settled.value.items)
    return tuple(unique.values())


def is_long_standing(issue: Issue, now: datetime) -> bool:
    return (
        now - issue.created_at > LONG_STANDING_AGE and now - issue.updated_at > LONG_STANDING_QUIET
    )


def is_unanswered(issue: Issue, now: datetime) -> bool:
    return issue.is_open and issue.comments == 0 and now - issue.created_at > RESPONSE_GRACE


def old_issues_all_read(page: Page[Issue], now: datetime) -> bool:
    """Whether an oldest-first page is certain to include every year-old issue."""
    if not page.capped:
        return True
    return bool(page.items) and now - page.items[-1].created_at <= LONG_STANDING_AGE


def analyse_issues(
    snapshot: RepositorySnapshot, open_issues: int | None, now: datetime
) -> Indicator:
    builder = IndicatorBuilder("issues")
    if not snapshot.repository.has_issues:
        builder.all_not_applicable(NO_TRACKER)
        return builder.build()

    recent = snapshot.recent_issues
    if recent.value is None:
        builder.unknown("resolution", recent.why)
        builder.unknown("response", recent.why)
    else:
        settled = snapshot.settled_issues
        issues = combined(recent.value, settled)
        gap = settled.why if settled and settled.value is None else None
        _check_resolution(builder, issues, now, gap)
        _check_response(builder, issues, now, gap)
    _check_long_standing(builder, snapshot, open_issues, now)
    return builder.build()


def _check_resolution(
    builder: IndicatorBuilder, issues: tuple[Issue, ...], now: datetime, gap: str | None
) -> None:
    due = [i for i in issues if now - i.created_at > RESOLUTION_GRACE]
    if len(due) < MINIMUM_SAMPLE:
        builder.unknown("resolution", gap or _too_few(len(due), "issue") + " (Older than 30 days.)")
        return
    closed = sum(not i.is_open for i in due)
    builder.graded(
        "resolution",
        rising(closed / len(due), zero=0.1, full=0.7),
        f"{closed} of {len(due)} sampled issues older than 30 days are closed "
        f"({percent(closed / len(due))}).",
    )


def _check_response(
    builder: IndicatorBuilder, issues: tuple[Issue, ...], now: datetime, gap: str | None
) -> None:
    due = [i for i in issues if now - i.created_at > RESPONSE_GRACE]
    if len(due) < MINIMUM_SAMPLE:
        builder.unknown("response", gap or _too_few(len(due), "issue") + " (Older than 14 days.)")
        return
    silent = sum(is_unanswered(i, now) for i in due)
    builder.graded(
        "response",
        falling(silent / len(due), full=0.1, zero=0.5),
        f"{silent} of {len(due)} sampled issues older than 14 days are open with no comments "
        f"({percent(silent / len(due))}).",
    )


def _check_long_standing(
    builder: IndicatorBuilder, snapshot: RepositorySnapshot, total: int | None, now: datetime
) -> None:
    oldest = snapshot.oldest_open_issues
    if oldest.value is None:
        builder.unknown("long_standing", oldest.why)
        return
    total = total if oldest.value.capped else len(oldest.value.items)
    if total is None:
        builder.unknown("long_standing", "The number of open issues could not be determined.")
        return
    if total < MINIMUM_SAMPLE:
        builder.unknown("long_standing", _too_few(total, "open issue"))
        return
    searched = snapshot.long_standing_issues
    stale = sum(is_long_standing(i, now) for i in oldest.value.items)
    if searched and searched.value and searched.value.total is not None:
        stale = min(searched.value.total, total)
    elif not old_issues_all_read(oldest.value, now):
        builder.unknown(
            "long_standing",
            f"At least {plural(stale, 'open issue')} fit, but there are more old issues than "
            "RepoLens reads, so the share is not known.",
        )
        return
    builder.graded(
        "long_standing",
        falling(stale / total, full=0.1, zero=0.6),
        f"{stale} of {plural(total, 'open issue')} are over a year old with no update in "
        f"180 days ({percent(stale / total)}).",
    )


def long_standing_finding(snapshot: RepositorySnapshot, now: datetime) -> IssueFinding:
    meaning = "Open issues over a year old that have had no update in 180 days."
    if not snapshot.repository.has_issues:
        return IssueFinding(count=None, is_minimum=False, examples=[], explanation=NO_TRACKER)
    page = snapshot.oldest_open_issues
    if page.value is None:
        return IssueFinding(count=None, is_minimum=False, examples=[], explanation=page.why)
    searched = snapshot.long_standing_issues
    if searched and searched.value:
        return _finding(
            list(searched.value.items),
            is_minimum=False,
            meaning=meaning,
            count=searched.value.total,
        )
    found = [i for i in page.value.items if is_long_standing(i, now)]
    return _finding(found, is_minimum=not old_issues_all_read(page.value, now), meaning=meaning)


def unanswered_finding(snapshot: RepositorySnapshot, now: datetime) -> IssueFinding:
    """Combine both issue samples, so old and new unanswered issues are found."""
    meaning = (
        "Open issues older than 14 days with no comments. Some may have been handled "
        "elsewhere, or need no reply."
    )
    if not snapshot.repository.has_issues:
        return IssueFinding(count=None, is_minimum=False, examples=[], explanation=NO_TRACKER)
    sources = (snapshot.oldest_open_issues, snapshot.recent_issues, snapshot.settled_issues)
    pages = [p.value for p in sources if p and p.value]
    if not pages:
        return IssueFinding(
            count=None,
            is_minimum=False,
            examples=[],
            explanation=snapshot.oldest_open_issues.why,
        )
    unique = {i.number: i for page in pages for i in page.items if is_unanswered(i, now)}
    oldest = snapshot.oldest_open_issues.value
    complete = oldest is not None and not oldest.capped
    return _finding(
        sorted(unique.values(), key=lambda i: i.created_at),
        is_minimum=not complete,
        meaning=meaning,
    )


def _finding(
    issues: list[Issue], *, is_minimum: bool, meaning: str, count: int | None = None
) -> IssueFinding:
    return IssueFinding(
        count=len(issues) if count is None else count,
        is_minimum=is_minimum,
        examples=[
            IssueReference(
                number=i.number,
                title=i.title,
                url=i.url,
                created_at=i.created_at,
                updated_at=i.updated_at,
                comments=i.comments,
            )
            for i in issues[:MAX_EXAMPLES]
        ],
        explanation=meaning,
    )


def closing_times(snapshot: RepositorySnapshot) -> tuple[float | None, int]:
    """Median days from opening to closing in the recent sample, and its size."""
    page = snapshot.recent_issues.value
    days = [
        (i.closed_at - i.created_at).total_seconds() / 86400
        for i in (combined(page, snapshot.settled_issues) if page else ())
        if i.closed_at is not None
    ]
    if len(days) < MINIMUM_SAMPLE:
        return None, len(days)
    return round(median(days), 1), len(days)
