"""Typed, normalised GitHub data. This is the analysis engine's only input."""

from dataclasses import dataclass
from datetime import datetime, timedelta

# How far back review comments are read.
REVIEW_WINDOW = timedelta(days=90)
# Ages at which an issue or pull request can fairly be judged.
RESOLUTION_GRACE = timedelta(days=30)
PULL_GRACE = timedelta(days=14)
LONG_STANDING_AGE = timedelta(days=365)
LONG_STANDING_QUIET = timedelta(days=180)


@dataclass(frozen=True)
class Fetched[T]:
    """A value from GitHub, or the reason it could not be determined."""

    value: T | None = None
    reason: str | None = None
    temporary: bool = False

    @classmethod
    def unavailable(cls, reason: str, *, temporary: bool = False) -> "Fetched[T]":
        """``temporary`` means a later attempt may well succeed."""
        return cls(value=None, reason=reason, temporary=temporary)

    @property
    def why(self) -> str:
        return self.reason or "GitHub did not provide this information."


@dataclass(frozen=True)
class Page[T]:
    """One page of results. ``capped`` means GitHub has more than we fetched.

    ``total`` is the exact number of matches, which only searches report.
    """

    items: tuple[T, ...]
    capped: bool
    total: int | None = None


@dataclass(frozen=True)
class Licence:
    name: str
    spdx_id: str | None


@dataclass(frozen=True)
class RepositoryInfo:
    owner: str
    name: str
    url: str
    description: str | None
    homepage: str | None
    language: str | None
    topics: tuple[str, ...]
    created_at: datetime
    updated_at: datetime
    pushed_at: datetime | None
    licence: Licence | None
    stars: int
    forks: int
    open_issues_and_pulls: int
    default_branch: str
    archived: bool
    is_fork: bool
    has_issues: bool
    has_discussions: bool


@dataclass(frozen=True)
class FileTree:
    paths: tuple[str, ...]
    truncated: bool


@dataclass(frozen=True)
class Readme:
    """``path`` is None when the repository has no README."""

    path: str | None
    text: str


@dataclass(frozen=True)
class Contributor:
    login: str
    contributions: int
    is_bot: bool
    url: str | None


@dataclass(frozen=True)
class ContributorList:
    items: tuple[Contributor, ...]
    capped: bool
    total: int | None


@dataclass(frozen=True)
class ContributorWeeks:
    """Commits per week for one contributor, as (week start, commits)."""

    login: str
    is_bot: bool
    weeks: tuple[tuple[datetime, int], ...]


@dataclass(frozen=True)
class Commit:
    author: str
    is_bot: bool
    committed_at: datetime


@dataclass(frozen=True)
class Issue:
    number: int
    title: str
    url: str
    is_open: bool
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None
    comments: int
    author: str
    is_bot: bool
    is_external: bool


@dataclass(frozen=True)
class PullRequest:
    number: int
    is_open: bool
    created_at: datetime
    closed_at: datetime | None
    merged_at: datetime | None
    author: str
    is_bot: bool
    is_external: bool


@dataclass(frozen=True)
class ReviewComment:
    reviewer: str
    is_bot: bool
    pull_url: str
    created_at: datetime


@dataclass(frozen=True)
class Release:
    tag: str
    published_at: datetime


@dataclass(frozen=True)
class CommunityProfile:
    """Files GitHub recognises, including an organisation's shared defaults."""

    code_of_conduct: bool
    contributing: bool
    issue_template: bool
    pull_request_template: bool


@dataclass(frozen=True)
class RepositorySnapshot:
    repository: RepositoryInfo
    tree: Fetched[FileTree]
    readme: Fetched[Readme]
    community: Fetched[CommunityProfile]
    contributors: Fetched[ContributorList]
    contributor_weeks: Fetched[tuple[ContributorWeeks, ...]]
    weekly_commits: Fetched[tuple[int, ...]]
    commits: Fetched[Page[Commit]]
    oldest_open_issues: Fetched[Page[Issue]]
    recent_issues: Fetched[Page[Issue]]
    recent_pulls: Fetched[Page[PullRequest]]
    open_pull_count: Fetched[int]
    review_comments: Fetched[Page[ReviewComment]]
    releases: Fetched[Page[Release]]
    # Only fetched when the resources above cannot answer the question. Otherwise None.
    settled_issues: Fetched[Page[Issue]] | None = None
    settled_pulls: Fetched[Page[PullRequest]] | None = None
    long_standing_issues: Fetched[Page[Issue]] | None = None
    shared_security_policy: Fetched[bool] | None = None
