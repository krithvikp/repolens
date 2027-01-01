"""Errors that are safe to show to API clients."""

from datetime import datetime


class RepoLensError(Exception):
    """Base class. ``message`` is shown to users, so it must never hold secrets."""

    status_code = 500
    code = "internal_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidRepositoryUrl(RepoLensError):
    status_code = 422
    code = "invalid_repository_url"


class RepositoryNotFound(RepoLensError):
    """Missing and private repositories are deliberately indistinguishable."""

    status_code = 404
    code = "repository_not_found"

    def __init__(self) -> None:
        super().__init__(
            "No public repository was found at this address. It may be private, "
            "renamed, deleted or misspelled. RepoLens only analyses public repositories."
        )


class RepositoryBlocked(RepoLensError):
    status_code = 451
    code = "repository_blocked"

    def __init__(self) -> None:
        super().__init__("GitHub has made this repository unavailable.")


class GitHubRateLimited(RepoLensError):
    status_code = 429
    code = "github_rate_limited"

    def __init__(self, reset_at: datetime | None = None) -> None:
        super().__init__(
            "The GitHub API rate limit for this RepoLens server has been reached. "
            "Try again after it resets, or configure a GitHub token for a higher limit."
        )
        self.reset_at = reset_at


class GitHubAuthenticationFailed(RepoLensError):
    status_code = 502
    code = "github_authentication_failed"

    def __init__(self) -> None:
        super().__init__(
            "GitHub rejected this server's credentials. The administrator should "
            "check REPOLENS_GITHUB_TOKEN."
        )


class GitHubUnavailable(RepoLensError):
    status_code = 502
    code = "github_unavailable"

    def __init__(self, message: str = "GitHub could not be reached. Try again shortly.") -> None:
        super().__init__(message)
