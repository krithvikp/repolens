"""Public API schema. The frontend mirrors these types in ``src/api/types.ts``."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# Raise this when the report's shape or scoring changes, so old cached reports are ignored.
REPORT_VERSION = 2

CheckStatus = Literal["pass", "partial", "fail", "unknown", "not_applicable"]
Priority = Literal["high", "medium", "low"]
BucketUnit = Literal["day", "week", "month"]


class Schema(BaseModel):
    model_config = ConfigDict(frozen=True)


class AnalysisRequest(Schema):
    url: str = Field(max_length=500, examples=["https://github.com/fastapi/fastapi"])
    refresh: bool = Field(default=False, description="Ask for new data instead of a saved report.")


class LicenceSummary(Schema):
    name: str
    spdx_id: str | None


class RepositorySummary(Schema):
    owner: str
    name: str
    url: str
    description: str | None
    homepage: str | None
    language: str | None
    topics: list[str]
    created_at: datetime
    updated_at: datetime
    pushed_at: datetime | None
    licence: LicenceSummary | None
    stars: int
    forks: int
    open_issues: int | None = Field(description="Excludes pull requests. Null if unknown.")
    open_pull_requests: int | None
    contributors: int | None = Field(description="Includes anonymous authors when over 100.")
    default_branch: str
    archived: bool
    is_fork: bool


class Check(Schema):
    id: str
    label: str
    status: CheckStatus
    points: float | None = Field(description="Null when the check was not scored.")
    max_points: float
    detail: str = Field(description="What was observed, in plain language.")


class Indicator(Schema):
    id: str
    label: str
    score: int | None = Field(description="0 to 100. Null when too little was known to score it.")
    coverage: float = Field(description="Share of applicable points that could be assessed.")
    weight: int
    checks: list[Check]
    limitations: list[str]


class OverallScore(Schema):
    score: int | None
    scored_indicators: int
    total_indicators: int


class DocumentationItem(Schema):
    id: str
    label: str
    status: CheckStatus
    evidence: str
    why_it_matters: str
    suggestion: str | None


class ContributorShare(Schema):
    login: str
    url: str | None
    contributions: int
    share: float = Field(description="Share of commits by the human contributors listed.")


class TrendPoint(Schema):
    start: date
    value: int


class OpenedClosedPoint(Schema):
    start: date
    opened: int
    closed: int = Field(description="Items opened in this period that have since been closed.")


class ActivitySeries(Schema):
    unit: BucketUnit
    sample_size: int
    complete: bool = Field(description="False when only the 100 most recent items were read.")
    points: list[OpenedClosedPoint]


class ContributorAnalytics(Schema):
    top_contributors: list[ContributorShare]
    other_contributions: int
    distribution_note: str
    weekly_commits: list[TrendPoint] | None
    active_contributors: list[TrendPoint] | None
    recent_authors: int | None
    recent_authors_is_minimum: bool
    pull_requests: ActivitySeries | None
    issues: ActivitySeries | None


class IssueReference(Schema):
    number: int
    title: str
    url: str
    created_at: datetime
    updated_at: datetime
    comments: int


class IssueFinding(Schema):
    count: int | None
    is_minimum: bool = Field(description="True when GitHub has more issues than were read.")
    examples: list[IssueReference]
    explanation: str


class ReviewActivity(Schema):
    window_days: int
    comments: int
    is_minimum: bool
    pull_requests: int
    reviewers: int


class MaintenanceReport(Schema):
    last_commit_at: datetime | None
    latest_release_tag: str | None
    latest_release_at: datetime | None
    long_standing: IssueFinding
    unanswered: IssueFinding
    median_days_to_close: float | None
    closed_sample_size: int
    reviews: ReviewActivity | None
    observations: list[str]
    limitations: list[str]


class Recommendation(Schema):
    id: str
    indicator: str
    title: str
    priority: Priority
    missing: str
    why_it_matters: str
    steps: list[str]
    learn_more_url: str | None


class DataGap(Schema):
    section: str
    reason: str
    temporary: bool = Field(description="Whether analysing again later may fill the gap.")


class RateLimitStatus(Schema):
    remaining: int
    limit: int
    reset_at: datetime


class AnalysisReport(Schema):
    report_version: int
    generated_at: datetime
    repository: RepositorySummary
    overall: OverallScore
    indicators: list[Indicator]
    documentation: list[DocumentationItem]
    contributors: ContributorAnalytics
    maintenance: MaintenanceReport
    recommendations: list[Recommendation]
    data_gaps: list[DataGap]
    rate_limit: RateLimitStatus | None


class RecordedCheck(Check):
    indicator: str


class ScoreRecord(Schema):
    """What is kept of a report after a newer one replaces it. Not part of the API."""

    generated_at: datetime
    score: int | None
    checks: list[RecordedCheck]


class CheckChange(Schema):
    id: str
    label: str
    indicator: str = Field(description="The indicator's label.")
    before: float | None = Field(description="Points before. Null when it was not scored.")
    after: float | None = Field(description="Points after. Null when it was not scored.")
    max_points: float
    detail: str = Field(description="What was observed after the change.")


class HistoryPoint(Schema):
    generated_at: datetime
    score: int | None
    changes: list[CheckChange] = Field(description="Checks whose points changed since the last.")


class AnalysisResponse(Schema):
    report: AnalysisReport
    history: list[HistoryPoint] = Field(
        description="Earlier scores under the current rules, oldest first. Reports with "
        "temporary gaps are left out."
    )
    cached: bool
    stale_reason: str | None = Field(
        default=None,
        description="Set when new data could not be loaded and an old report is shown.",
    )


class CheckMethod(Schema):
    label: str
    max_points: float
    rule: str


class IndicatorMethod(Schema):
    id: str
    label: str
    weight: int
    summary: str
    checks: list[CheckMethod]
    limitations: list[str]


class Methodology(Schema):
    scoring: list[str]
    indicators: list[IndicatorMethod]


class ErrorBody(Schema):
    code: str
    message: str
    retry_at: datetime | None = None


class ErrorResponse(Schema):
    error: ErrorBody


class HealthResponse(Schema):
    status: Literal["ok"]
    version: str
    github_authenticated: bool
