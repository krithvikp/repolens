"""Gathers everything the analysis needs from GitHub for one repository."""

import asyncio
import base64
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any

from app.analysis import files as patterns
from app.errors import GitHubRateLimited, GitHubUnavailable, RepositoryNotFound
from app.github.client import GitHubClient, GitHubRequestFailed, GitHubResponse, RateLimit
from app.github.models import (
    LONG_STANDING_AGE,
    LONG_STANDING_QUIET,
    PULL_GRACE,
    RESOLUTION_GRACE,
    REVIEW_WINDOW,
    Commit,
    CommunityProfile,
    Contributor,
    ContributorList,
    ContributorWeeks,
    Fetched,
    FileTree,
    Issue,
    Licence,
    Page,
    PullRequest,
    Readme,
    Release,
    RepositoryInfo,
    RepositorySnapshot,
    ReviewComment,
)
from app.github.urls import RepositoryRef

logger = logging.getLogger(__name__)

PAGE_SIZE = 100
# The most requests made after the first one. Searches have a rate limit of their own.
REQUESTS_PER_ANALYSIS = 17
# Look further back when the latest page has fewer items than this that are old enough to judge.
ENOUGH_SETTLED = 20
SEARCH_LIMITED = "GitHub's search limit was reached. Re-analyse in a minute."
PENDING_REASON = "GitHub is still calculating these statistics. Re-analyse in a few minutes."
# Accounts that only automation uses, but that GitHub lists as ordinary users.
AUTOMATION = frozenset({"bors", "claude", "copilot", "cursoragent", "k8s-ci-robot", "web-flow"})
INSIDERS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})


class StatisticsPending(Exception):
    """GitHub answered 202: it is computing the statistics in the background."""


@dataclass(frozen=True)
class Collected:
    snapshot: RepositorySnapshot
    rate_limit: RateLimit | None


class RepositoryCollector:
    def __init__(self, client: GitHubClient) -> None:
        self._client = client

    @property
    def authenticated(self) -> bool:
        return self._client.authenticated

    async def collect(self, ref: RepositoryRef, *, now: datetime | None = None) -> Collected:
        """Fetch a public repository.

        The repository itself must load. Any other resource may fail on its own and
        is then recorded as unavailable, except for rate limiting, which stops the
        run so that an incomplete report is never mistaken for a finished one.
        """
        now = now or datetime.now(UTC)
        try:
            response = await self._client.get(f"/repos/{ref.owner}/{ref.name}")
        except GitHubRequestFailed as error:
            if error.status == 404:
                raise RepositoryNotFound() from error
            raise GitHubUnavailable("GitHub refused to share this repository.") from error

        # A configured token may be able to read private repositories. Never analyse them.
        data = response.data
        if data.get("private", True) or data.get("visibility", "public") != "public":
            raise RepositoryNotFound()

        limit = response.rate_limit
        if limit is not None and limit.remaining < REQUESTS_PER_ANALYSIS:
            raise GitHubRateLimited(limit.reset_at)

        try:
            repository = _repository(data)
        except (KeyError, TypeError, ValueError) as error:
            raise GitHubUnavailable("GitHub sent a response that could not be read.") from error
        snapshot = await self._collect_details(repository, now)
        return Collected(await self._fill_gaps(snapshot, now), limit)

    async def _collect_details(
        self, repository: RepositoryInfo, now: datetime
    ) -> RepositorySnapshot:
        base = f"/repos/{repository.owner}/{repository.name}"
        # A task group cancels the remaining requests as soon as one is rate limited.
        try:
            async with asyncio.TaskGroup() as group:

                def start[T](name: str, load: Callable[[str], Awaitable[T]]) -> Any:
                    return group.create_task(_guard(name, load, base))

                tree = start("files", self._tree)
                readme = start("README", self._readme)
                community = start("community profile", self._community)
                contributors = start("contributors", self._contributors)
                contributor_weeks = start("contributor statistics", self._contributor_weeks)
                weekly = start("commit statistics", self._weekly_commits)
                commits = start("commits", self._commits)
                oldest = start("open issues", self._oldest_open_issues)
                recent = start("recent issues", self._recent_issues)
                pulls = start("pull requests", self._recent_pulls)
                open_pulls = start("open pull requests", self._open_pull_count)
                since = now - REVIEW_WINDOW
                reviews = start("review comments", lambda path: self._review_comments(path, since))
                releases = start("releases", self._releases)
        except* GitHubRateLimited as group_error:
            limited = next(e for e in group_error.exceptions if isinstance(e, GitHubRateLimited))
            raise limited from None

        return RepositorySnapshot(
            repository=repository,
            tree=tree.result(),
            readme=readme.result(),
            community=community.result(),
            contributors=contributors.result(),
            contributor_weeks=contributor_weeks.result(),
            weekly_commits=weekly.result(),
            commits=commits.result(),
            oldest_open_issues=oldest.result(),
            recent_issues=recent.result(),
            recent_pulls=pulls.result(),
            open_pull_count=open_pulls.result(),
            review_comments=reviews.result(),
            releases=releases.result(),
        )

    async def _fill_gaps(self, snapshot: RepositorySnapshot, now: datetime) -> RepositorySnapshot:
        """Ask more precise questions where the first answers were not enough.

        The latest 100 issues of a busy repository are all a few days old, which is too
        new to tell whether they get resolved.
        """
        repository = snapshot.repository
        base = f"/repos/{repository.owner}/{repository.name}"
        scope = f"repo:{repository.owner}/{repository.name}"
        loads: dict[str, tuple[str, Callable[[str], Awaitable[Any]]]] = {}

        if repository.has_issues:
            if _needs_older(snapshot.recent_issues.value, now - RESOLUTION_GRACE):
                query = f"{scope} is:issue created:<{_stamp(now - RESOLUTION_GRACE)}"
                loads["settled_issues"] = (
                    "older issues",
                    lambda _: self._search(query, _issue, order="desc"),
                )
            oldest = snapshot.oldest_open_issues.value
            year_ago = now - LONG_STANDING_AGE
            if (
                oldest
                and oldest.capped
                and not (oldest.items and oldest.items[-1].created_at >= year_ago)
            ):
                stale = (
                    f"{scope} is:issue is:open created:<{_stamp(year_ago)} "
                    f"updated:<{_stamp(now - LONG_STANDING_QUIET)}"
                )
                loads["long_standing_issues"] = (
                    "long-standing issues",
                    lambda _: self._search(stale, _issue, order="asc"),
                )
        if _needs_older(snapshot.recent_pulls.value, now - PULL_GRACE):
            pulls = f"{scope} is:pr created:<{_stamp(now - PULL_GRACE)}"
            loads["settled_pulls"] = (
                "older pull requests",
                lambda _: self._search(pulls, _pull, order="desc"),
            )
        tree = snapshot.tree.value
        if tree and not tree.truncated and not _has_security_policy(tree):
            loads["shared_security_policy"] = (
                "shared security policy",
                lambda _: self._shared_security_policy(repository.owner),
            )

        try:
            async with asyncio.TaskGroup() as group:
                tasks = {
                    field: group.create_task(_guard(name, load, base))
                    for field, (name, load) in loads.items()
                }
        except* GitHubRateLimited as group_error:
            limited = next(e for e in group_error.exceptions if isinstance(e, GitHubRateLimited))
            raise limited from None
        found: dict[str, Any] = {field: task.result() for field, task in tasks.items()}
        return replace(snapshot, **found)

    async def _search[T](
        self, query: str, parse: Callable[[dict[str, Any]], T], *, order: str
    ) -> Page[T]:
        try:
            response = await self._client.get(
                "/search/issues",
                {"q": query, "sort": "created", "order": order, "per_page": PAGE_SIZE},
            )
        except GitHubRateLimited as error:
            # Searches are limited per minute, so this must not stop the whole analysis.
            raise GitHubUnavailable(SEARCH_LIMITED) from error
        if response.data["incomplete_results"]:
            raise GitHubUnavailable("GitHub could not finish the search. Re-analyse in a minute.")
        return Page(
            tuple(parse(i) for i in response.data["items"]),
            response.has_next,
            total=response.data["total_count"],
        )

    async def _shared_security_policy(self, owner: str) -> bool:
        """Whether the owner shares a policy with all of their repositories.

        GitHub only uses the defaults of a public repository called ".github".
        """
        path = f"/repos/{owner}/.github"
        try:
            data = (await self._client.get(path)).data
            if data.get("private", True) or data.get("visibility", "public") != "public":
                return False
            return _has_security_policy(await self._tree(path))
        except GitHubRequestFailed as error:
            if error.status == 404:
                return False
            raise

    async def _tree(self, base: str) -> FileTree:
        try:
            response = await self._client.get(f"{base}/git/trees/HEAD", {"recursive": 1})
        except GitHubRequestFailed as error:
            if error.status == 409:  # The repository has no commits yet.
                return FileTree((), truncated=False)
            raise
        paths = tuple(e["path"] for e in response.data["tree"] if e["type"] == "blob")
        truncated = bool(response.data["truncated"])
        if truncated:
            # The list was cut off part-way, so read the top level, where key files live.
            try:
                top = (await self._client.get(f"{base}/git/trees/HEAD")).data["tree"]
            except (GitHubRequestFailed, GitHubUnavailable):
                top = []
            paths = tuple(dict.fromkeys((*paths, *(e["path"] for e in top if e["type"] == "blob"))))
        return FileTree(paths, truncated=truncated)

    async def _readme(self, base: str) -> Readme:
        try:
            response = await self._client.get(f"{base}/readme")
        except GitHubRequestFailed as error:
            if error.status == 404:
                return Readme(None, "")
            raise
        content = base64.b64decode(response.data["content"])
        return Readme(response.data["path"], content.decode("utf-8", errors="replace"))

    async def _community(self, base: str) -> CommunityProfile:
        files = (await self._client.get(f"{base}/community/profile")).data["files"]
        return CommunityProfile(
            code_of_conduct=bool(files.get("code_of_conduct_file") or files.get("code_of_conduct")),
            contributing=bool(files.get("contributing")),
            issue_template=bool(files.get("issue_template")),
            pull_request_template=bool(files.get("pull_request_template")),
        )

    async def _contributors(self, base: str) -> ContributorList:
        path = f"{base}/contributors"
        response = await self._client.get(path, {"per_page": PAGE_SIZE})
        items = tuple(
            Contributor(
                login=c["login"],
                contributions=c["contributions"],
                is_bot=_is_bot(c),
                url=c.get("html_url"),
            )
            for c in response.data or ()
        )
        total: int | None = len(items)
        if response.has_next:
            count = await self._client.get(path, {"per_page": 1, "anon": "true"})
            total = count.last_page
        return ContributorList(items, capped=response.has_next, total=total)

    async def _contributor_weeks(self, base: str) -> tuple[ContributorWeeks, ...]:
        response = await self._client.get(f"{base}/stats/contributors")
        _require_ready(response)
        return tuple(
            ContributorWeeks(
                login=entry["author"]["login"],
                is_bot=_is_bot(entry["author"]),
                weeks=tuple(
                    (datetime.fromtimestamp(week["w"], UTC), week["c"]) for week in entry["weeks"]
                ),
            )
            for entry in response.data or ()
            if entry.get("author")
        )

    async def _weekly_commits(self, base: str) -> tuple[int, ...]:
        response = await self._client.get(f"{base}/stats/participation")
        _require_ready(response)
        return tuple((response.data or {}).get("all", ()))

    async def _commits(self, base: str) -> Page[Commit]:
        try:
            response = await self._client.get(f"{base}/commits", {"per_page": PAGE_SIZE})
        except GitHubRequestFailed as error:
            if error.status == 409:
                return Page((), capped=False)
            raise
        return Page(tuple(_commit(c) for c in response.data), response.has_next)

    async def _oldest_open_issues(self, base: str) -> Page[Issue]:
        return await self._issues(base, state="open", direction="asc")

    async def _recent_issues(self, base: str) -> Page[Issue]:
        return await self._issues(base, state="all", direction="desc")

    async def _issues(self, base: str, *, state: str, direction: str) -> Page[Issue]:
        response = await self._client.get(
            f"{base}/issues",
            {"state": state, "sort": "created", "direction": direction, "per_page": PAGE_SIZE},
        )
        # GitHub lists pull requests as issues. They carry a "pull_request" key.
        items = tuple(_issue(i) for i in response.data if "pull_request" not in i)
        return Page(items, response.has_next)

    async def _recent_pulls(self, base: str) -> Page[PullRequest]:
        response = await self._client.get(
            f"{base}/pulls",
            {"state": "all", "sort": "created", "direction": "desc", "per_page": PAGE_SIZE},
        )
        return Page(tuple(_pull(p) for p in response.data), response.has_next)

    async def _open_pull_count(self, base: str) -> int:
        response = await self._client.get(f"{base}/pulls", {"state": "open", "per_page": 1})
        return response.last_page or len(response.data)

    async def _review_comments(self, base: str, since: datetime) -> Page[ReviewComment]:
        response = await self._client.get(
            f"{base}/pulls/comments",
            {
                "sort": "created",
                "direction": "desc",
                "since": _stamp(since),
                "per_page": PAGE_SIZE,
            },
        )
        comments = tuple(
            ReviewComment(
                reviewer=_login(c.get("user")),
                is_bot=_is_bot(c.get("user")),
                pull_url=c["pull_request_url"],
                created_at=_time(c["created_at"]),
            )
            for c in response.data
        )
        # "since" filters on the update time, so drop older comments that were edited.
        return Page(tuple(c for c in comments if c.created_at >= since), response.has_next)

    async def _releases(self, base: str) -> Page[Release]:
        response = await self._client.get(f"{base}/releases", {"per_page": 30})
        items = tuple(
            Release(r["tag_name"], _time(r["published_at"]))
            for r in response.data
            if r.get("published_at") and not r.get("draft")
        )
        return Page(items, response.has_next)


async def _guard[T](name: str, load: Callable[[str], Awaitable[T]], base: str) -> Fetched[T]:
    """Turn a failure of one resource into an explained gap in the report."""
    try:
        return Fetched(await load(base))
    except GitHubRateLimited:
        raise
    except StatisticsPending:
        return Fetched.unavailable(PENDING_REASON, temporary=True)
    except GitHubRequestFailed as error:
        logger.info("No %s for %s: %s", name, base, error)
        return Fetched.unavailable(f"GitHub did not provide {name} (status {error.status}).")
    except GitHubUnavailable as error:
        return Fetched.unavailable(error.message, temporary=True)
    except (KeyError, TypeError, ValueError):
        logger.exception("Unexpected %s response for %s", name, base)
        return Fetched.unavailable(f"GitHub's {name} response could not be read.")


def _require_ready(response: GitHubResponse) -> None:
    if response.status == 202:
        raise StatisticsPending


def _needs_older(page: Page[Issue] | Page[PullRequest] | None, cutoff: datetime) -> bool:
    if page is None or not page.capped:
        return False
    return sum(i.created_at < cutoff for i in page.items) < ENOUGH_SETTLED


def _has_security_policy(tree: FileTree) -> bool:
    return patterns.RepositoryFiles(tree).community_file(patterns.SECURITY) is not None


def _stamp(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _optional_time(value: str | None) -> datetime | None:
    return _time(value) if value else None


def _login(user: dict[str, Any] | None) -> str:
    return user["login"] if user else "ghost"


def _is_bot(user: dict[str, Any] | None) -> bool:
    if user is None:
        return False
    login = user["login"].lower()
    return user.get("type") == "Bot" or login.endswith("[bot]") or login in AUTOMATION


def _repository(data: dict[str, Any]) -> RepositoryInfo:
    licence = data.get("license")
    spdx = licence.get("spdx_id") if licence else None
    return RepositoryInfo(
        owner=data["owner"]["login"],
        name=data["name"],
        url=data["html_url"],
        description=data.get("description") or None,
        homepage=data.get("homepage") or None,
        language=data.get("language"),
        topics=tuple(data.get("topics") or ()),
        created_at=_time(data["created_at"]),
        updated_at=_time(data["updated_at"]),
        pushed_at=_optional_time(data.get("pushed_at")),
        licence=Licence(licence["name"], None if spdx == "NOASSERTION" else spdx)
        if licence
        else None,
        stars=data["stargazers_count"],
        forks=data["forks_count"],
        open_issues_and_pulls=data["open_issues_count"],
        default_branch=data["default_branch"],
        archived=bool(data.get("archived")),
        is_fork=bool(data.get("fork")),
        has_issues=bool(data.get("has_issues")),
        has_discussions=bool(data.get("has_discussions")),
    )


def _commit(data: dict[str, Any]) -> Commit:
    account = data.get("author") or None
    git = data["commit"]
    return Commit(
        # Commits whose email matches no GitHub account only carry a Git name.
        author=account["login"] if account else git["author"]["name"],
        is_bot=_is_bot(account),
        committed_at=_time(git["committer"]["date"]),
    )


def _issue(data: dict[str, Any]) -> Issue:
    return Issue(
        number=data["number"],
        title=data["title"],
        url=data["html_url"],
        is_open=data["state"] == "open",
        created_at=_time(data["created_at"]),
        updated_at=_time(data["updated_at"]),
        closed_at=_optional_time(data.get("closed_at")),
        comments=data["comments"],
        author=_login(data.get("user")),
        is_bot=_is_bot(data.get("user")),
        is_external=data.get("author_association") not in INSIDERS,
    )


def _pull(data: dict[str, Any]) -> PullRequest:
    # Search results are issues, with the merge time in a "pull_request" object.
    merged_at = data.get("merged_at") or (data.get("pull_request") or {}).get("merged_at")
    return PullRequest(
        number=data["number"],
        is_open=data["state"] == "open",
        created_at=_time(data["created_at"]),
        closed_at=_optional_time(data.get("closed_at")),
        merged_at=_optional_time(merged_at),
        author=_login(data.get("user")),
        is_bot=_is_bot(data.get("user")),
        is_external=data.get("author_association") not in INSIDERS,
    )
