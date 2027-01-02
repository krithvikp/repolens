"""Turns a repository snapshot into a report. Pure: no network, clock or database."""

from datetime import datetime

from app.analysis.contributors import (
    analyse_community,
    analyse_contributors,
    contributor_analytics,
)
from app.analysis.documentation import analyse_documentation, documentation_checklist
from app.analysis.issues import analyse_issues
from app.analysis.maintenance import analyse_maintenance, maintenance_report
from app.analysis.recommendations import recommend
from app.analysis.scoring import overall_score
from app.analysis.security import analyse_security
from app.analysis.structure import analyse_licence, analyse_organisation
from app.github.client import RateLimit
from app.github.models import RepositorySnapshot
from app.schemas import (
    REPORT_VERSION,
    AnalysisReport,
    DataGap,
    LicenceSummary,
    RateLimitStatus,
    RepositorySummary,
)


def count_open_issues(snapshot: RepositorySnapshot) -> int | None:
    """GitHub's own count includes pull requests, so subtract them."""
    if not snapshot.repository.has_issues or snapshot.open_pull_count.value is None:
        return None
    return max(0, snapshot.repository.open_issues_and_pulls - snapshot.open_pull_count.value)


def build_report(
    snapshot: RepositorySnapshot, *, now: datetime, rate_limit: RateLimit | None = None
) -> AnalysisReport:
    open_issues = count_open_issues(snapshot)
    documentation = analyse_documentation(snapshot)
    maintenance = analyse_maintenance(snapshot, now)
    licence = analyse_licence(snapshot)
    security = analyse_security(snapshot)
    indicators = [
        documentation,
        maintenance,
        analyse_issues(snapshot, open_issues, now),
        analyse_contributors(snapshot, now),
        licence,
        security,
        analyse_organisation(snapshot),
        analyse_community(snapshot),
    ]
    return AnalysisReport(
        report_version=REPORT_VERSION,
        generated_at=now,
        repository=_summary(snapshot, open_issues),
        overall=overall_score(indicators),
        indicators=indicators,
        documentation=documentation_checklist(documentation, licence, security),
        contributors=contributor_analytics(snapshot, now),
        maintenance=maintenance_report(snapshot, maintenance, now),
        recommendations=recommend(indicators, archived=snapshot.repository.archived),
        data_gaps=_data_gaps(snapshot),
        rate_limit=RateLimitStatus(
            remaining=rate_limit.remaining, limit=rate_limit.limit, reset_at=rate_limit.reset_at
        )
        if rate_limit
        else None,
    )


def _summary(snapshot: RepositorySnapshot, open_issues: int | None) -> RepositorySummary:
    repository = snapshot.repository
    licence = repository.licence
    contributors = snapshot.contributors.value
    return RepositorySummary(
        owner=repository.owner,
        name=repository.name,
        url=repository.url,
        description=repository.description,
        homepage=repository.homepage,
        language=repository.language,
        topics=list(repository.topics),
        created_at=repository.created_at,
        updated_at=repository.updated_at,
        pushed_at=repository.pushed_at,
        licence=LicenceSummary(name=licence.name, spdx_id=licence.spdx_id) if licence else None,
        stars=repository.stars,
        forks=repository.forks,
        open_issues=open_issues,
        open_pull_requests=snapshot.open_pull_count.value,
        contributors=contributors.total if contributors else None,
        default_branch=repository.default_branch,
        archived=repository.archived,
        is_fork=repository.is_fork,
    )


def _data_gaps(snapshot: RepositorySnapshot) -> list[DataGap]:
    resources = {
        "File list": snapshot.tree,
        "README": snapshot.readme,
        "Community profile": snapshot.community,
        "Contributors": snapshot.contributors,
        "Monthly contributor statistics": snapshot.contributor_weeks,
        "Weekly commit statistics": snapshot.weekly_commits,
        "Commits": snapshot.commits,
        "Open issues": snapshot.oldest_open_issues,
        "Recent issues": snapshot.recent_issues,
        "Pull requests": snapshot.recent_pulls,
        "Open pull request count": snapshot.open_pull_count,
        "Review comments": snapshot.review_comments,
        "Releases": snapshot.releases,
        "Older issues": snapshot.settled_issues,
        "Older pull requests": snapshot.settled_pulls,
        "Long-standing issues": snapshot.long_standing_issues,
        "Shared security policy": snapshot.shared_security_policy,
    }
    gaps = [
        DataGap(section=section, reason=resource.why, temporary=resource.temporary)
        for section, resource in resources.items()
        if resource is not None and resource.value is None
    ]
    if snapshot.tree.value is not None and snapshot.tree.value.truncated:
        gaps.append(
            DataGap(
                section="File list",
                reason="The repository has too many files for GitHub to list in full.",
                temporary=False,
            )
        )
    return gaps
