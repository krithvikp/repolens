"""Maintenance activity: the scored indicator and the maintenance report."""

from datetime import datetime, timedelta

from app.analysis.issues import (
    MINIMUM_SAMPLE,
    closing_times,
    combined,
    long_standing_finding,
    unanswered_finding,
)
from app.analysis.scoring import IndicatorBuilder, rising
from app.analysis.text import ago, days_between, percent, plural
from app.github.models import PULL_GRACE, REVIEW_WINDOW, Release, RepositorySnapshot
from app.schemas import Indicator, MaintenanceReport, ReviewActivity

WEEKS_PER_PERIOD = 4
PERIODS = 13
MINIMUM_PERIODS = 3


def last_commit_at(snapshot: RepositorySnapshot) -> datetime | None:
    page = snapshot.commits.value
    return max((c.committed_at for c in page.items), default=None) if page else None


def latest_release(snapshot: RepositorySnapshot) -> Release | None:
    page = snapshot.releases.value
    return max(page.items, key=lambda r: r.published_at, default=None) if page else None


def active_periods(weekly: tuple[int, ...], age: timedelta) -> tuple[int, int]:
    """Count 4-week periods with a commit, working back from the latest week.

    Periods before the repository existed are left out, unless they have commits:
    an imported repository or a fork brings its earlier history along.
    """
    recent = weekly[-PERIODS * WEEKS_PER_PERIOD :]
    periods = [
        sum(recent[max(0, end - WEEKS_PER_PERIOD) : end])
        for end in range(len(recent), 0, -WEEKS_PER_PERIOD)
    ]
    existed = age // timedelta(weeks=WEEKS_PER_PERIOD)
    oldest_active = max((n for n, total in enumerate(periods, start=1) if total), default=0)
    counted = periods[: max(existed, oldest_active)]
    return sum(total > 0 for total in counted), len(counted)


def _recency(days: int, steps: tuple[tuple[int, float], ...]) -> float:
    return next((fraction for limit, fraction in steps if days <= limit), 0.0)


def analyse_maintenance(snapshot: RepositorySnapshot, now: datetime) -> Indicator:
    builder = IndicatorBuilder("maintenance")

    committed = last_commit_at(snapshot)
    if committed is not None:
        days = days_between(committed, now)
        builder.graded(
            "last_commit",
            _recency(days, ((30, 1), (90, 0.75), (180, 0.5), (365, 0.25))),
            f"The latest commit on the default branch was {ago(committed, now)}.",
        )
    elif snapshot.commits.value is not None:
        builder.graded("last_commit", 0, "The default branch has no commits.")
    else:
        builder.unknown("last_commit", snapshot.commits.why)

    weekly = snapshot.weekly_commits
    if weekly.value:
        active, periods = active_periods(weekly.value, now - snapshot.repository.created_at)
        if periods < MINIMUM_PERIODS:
            builder.unknown(
                "commit_rhythm",
                f"The repository is too new to judge. At least {MINIMUM_PERIODS * WEEKS_PER_PERIOD}"
                " weeks are needed.",
            )
        else:
            builder.graded(
                "commit_rhythm",
                active / periods,
                f"{active} of the last {periods} four-week periods contain a commit.",
            )
    elif weekly.value is not None:
        builder.unknown("commit_rhythm", "GitHub has no commit statistics for this repository.")
    else:
        builder.unknown("commit_rhythm", weekly.why)

    _check_pulls(builder, snapshot, now)

    release = latest_release(snapshot)
    if release is not None:
        builder.graded(
            "release",
            _recency(days_between(release.published_at, now), ((180, 1), (365, 0.5))),
            f"{release.tag} was released {ago(release.published_at, now)}.",
        )
    elif snapshot.releases.value is not None:
        builder.not_applicable("release", "The project does not publish GitHub releases.")
    else:
        builder.unknown("release", snapshot.releases.why)

    builder.passed_if(
        "not_archived",
        not snapshot.repository.archived,
        "The repository is open to changes.",
        "The owner has archived this repository, so it is read-only.",
    )
    return builder.build()


def _check_pulls(builder: IndicatorBuilder, snapshot: RepositorySnapshot, now: datetime) -> None:
    pulls = snapshot.recent_pulls
    if pulls.value is None:
        builder.unknown("pull_resolution", pulls.why)
        return
    settled = snapshot.settled_pulls
    due = [p for p in combined(pulls.value, settled) if now - p.created_at > PULL_GRACE]
    if len(due) < MINIMUM_SAMPLE:
        builder.unknown(
            "pull_resolution",
            settled.why
            if settled and settled.value is None
            else f"Only {plural(len(due), 'pull request')} older than 14 days to judge from. "
            f"At least {MINIMUM_SAMPLE} are needed.",
        )
        return
    resolved = sum(not p.is_open for p in due)
    merged = sum(p.merged_at is not None for p in due)
    builder.graded(
        "pull_resolution",
        rising(resolved / len(due), zero=0.3, full=0.9),
        f"{resolved} of {len(due)} sampled pull requests older than 14 days are resolved "
        f"({percent(resolved / len(due))}), {merged} of them merged.",
    )


def review_activity(snapshot: RepositorySnapshot) -> ReviewActivity | None:
    page = snapshot.review_comments.value
    if page is None:
        return None
    people = [c for c in page.items if not c.is_bot]
    return ReviewActivity(
        window_days=REVIEW_WINDOW.days,
        comments=len(people),
        is_minimum=page.capped,
        pull_requests=len({c.pull_url for c in people}),
        reviewers=len({c.reviewer for c in people}),
    )


def maintenance_report(
    snapshot: RepositorySnapshot, indicator: Indicator, now: datetime
) -> MaintenanceReport:
    release = latest_release(snapshot)
    median_days, closed = closing_times(snapshot)
    return MaintenanceReport(
        last_commit_at=last_commit_at(snapshot),
        latest_release_tag=release.tag if release else None,
        latest_release_at=release.published_at if release else None,
        long_standing=long_standing_finding(snapshot, now),
        unanswered=unanswered_finding(snapshot, now),
        median_days_to_close=median_days,
        closed_sample_size=closed,
        reviews=review_activity(snapshot),
        observations=_observations(snapshot, now),
        limitations=[
            *indicator.limitations,
            "RepoLens does not label projects as abandoned. Only the owner knows their plans.",
        ],
    )


def _observations(snapshot: RepositorySnapshot, now: datetime) -> list[str]:
    """Patterns that take more than one signal to see. Never a verdict."""
    notes: list[str] = []
    if snapshot.repository.archived:
        notes.append(
            "The owner archived this repository. New issues and pull requests are not accepted."
        )
    signals = {
        "commits": last_commit_at(snapshot),
        "releases": release.published_at if (release := latest_release(snapshot)) else None,
        "review comments": max((c.created_at for c in page.items), default=None)
        if (page := snapshot.review_comments.value)
        else None,
    }
    window = timedelta(days=90)
    recent = [name for name, moment in signals.items() if moment and now - moment <= window]
    committed = signals["commits"]
    if recent:
        notes.append(f"Activity in the last 90 days is visible in: {', '.join(recent)}.")
    elif committed is not None:
        notes.append(
            f"No commits, releases or review comments were seen in the last 90 days. The latest "
            f"commit was {ago(committed, now)}. The project may be stable, paused or moving "
            "elsewhere. This data cannot tell which."
        )
    pushed = snapshot.repository.pushed_at
    if committed and pushed and pushed - committed > timedelta(days=30):
        notes.append(
            f"Something was pushed {ago(pushed, now)}, later than the latest default-branch "
            "commit. Work may be happening on other branches."
        )
    return notes
