"""A small read-only client for the GitHub REST API."""

import asyncio
import logging
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from app import __version__
from app.config import Settings
from app.errors import (
    GitHubAuthenticationFailed,
    GitHubRateLimited,
    GitHubUnavailable,
    RepositoryBlocked,
)

logger = logging.getLogger(__name__)

API_ROOT = "https://api.github.com"
API_VERSION = "2022-11-28"
SERVER_ERROR_RETRIES = 2
PENDING_RETRIES = 3

Sleep = Callable[[float], Awaitable[None]]


class GitHubRequestFailed(Exception):
    """A single endpoint refused a request. Other endpoints may still work."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(f"GitHub responded {status}: {message}")
        self.status = status


@dataclass(frozen=True)
class RateLimit:
    remaining: int
    limit: int
    reset_at: datetime


@dataclass(frozen=True)
class GitHubResponse:
    status: int
    data: Any
    has_next: bool
    last_page: int | None
    rate_limit: RateLimit | None


def build_http_client(settings: Settings) -> httpx.AsyncClient:
    """Create the HTTP client. httpx drops the token on cross-origin redirects."""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": API_VERSION,
        "User-Agent": f"RepoLens/{__version__}",
    }
    if settings.github_token is not None:
        headers["Authorization"] = f"Bearer {settings.github_token.get_secret_value()}"
    return httpx.AsyncClient(
        base_url=API_ROOT,
        headers=headers,
        timeout=settings.github_timeout_seconds,
        follow_redirects=True,
    )


class GitHubClient:
    def __init__(
        self, http: httpx.AsyncClient, *, concurrency: int = 4, sleep: Sleep = asyncio.sleep
    ) -> None:
        self._http = http
        self._slots = asyncio.Semaphore(concurrency)
        self._sleep = sleep

    @property
    def authenticated(self) -> bool:
        return "Authorization" in self._http.headers

    async def get(self, path: str, params: Mapping[str, str | int] | None = None) -> GitHubResponse:
        """GET a JSON resource.

        Status 202 means GitHub is still computing statistics. It is retried a few
        times and then returned, so the caller can report the data as pending.
        """
        for attempt in range(PENDING_RETRIES + 1):
            response = await self._send(path, params)
            if response.status_code != 202 or attempt == PENDING_RETRIES:
                break
            await self._sleep(1.5 * (attempt + 1))
        return self._parse(path, response)

    async def _send(self, path: str, params: Mapping[str, str | int] | None) -> httpx.Response:
        for attempt in range(SERVER_ERROR_RETRIES + 1):
            final = attempt == SERVER_ERROR_RETRIES
            try:
                async with self._slots:
                    response = await self._http.get(path, params=params)
            except httpx.HTTPError as error:
                logger.warning("GitHub request failed: %s (%s)", path, type(error).__name__)
                if final:
                    raise GitHubUnavailable() from error
            else:
                if response.status_code < 500 or final:
                    return response
                logger.warning("GitHub returned %s for %s", response.status_code, path)
            await self._sleep(0.5 * 2**attempt)
        raise AssertionError("unreachable")

    def _parse(self, path: str, response: httpx.Response) -> GitHubResponse:
        status = response.status_code
        rate_limit = _rate_limit(response.headers)
        if status >= 400:
            self._raise_for_error(path, response, rate_limit)
        try:
            data = response.json() if response.content else None
        except ValueError as error:
            raise GitHubUnavailable("GitHub sent a response that could not be read.") from error
        last = response.links.get("last", {}).get("url")
        return GitHubResponse(
            status=status,
            data=data,
            has_next="next" in response.links,
            last_page=_page_number(last) if last else None,
            rate_limit=rate_limit,
        )

    @staticmethod
    def _raise_for_error(path: str, response: httpx.Response, rate_limit: RateLimit | None) -> None:
        status = response.status_code
        message = _error_message(response)
        logger.info("GitHub error %s for %s: %s", status, path, message)
        if status == 401:
            raise GitHubAuthenticationFailed()
        if status == 451:
            raise RepositoryBlocked()
        if status >= 500:
            raise GitHubUnavailable("GitHub is having problems. Try again shortly.")
        if status in {403, 429}:
            retry_after = response.headers.get("retry-after", "")
            if retry_after.isdigit():
                raise GitHubRateLimited(datetime.now(UTC) + timedelta(seconds=int(retry_after)))
            if rate_limit is not None and rate_limit.remaining == 0:
                raise GitHubRateLimited(rate_limit.reset_at)
            if status == 429 or "rate limit" in message.lower():
                raise GitHubRateLimited()
        raise GitHubRequestFailed(status, message)


def _rate_limit(headers: httpx.Headers) -> RateLimit | None:
    try:
        return RateLimit(
            remaining=int(headers["x-ratelimit-remaining"]),
            limit=int(headers["x-ratelimit-limit"]),
            reset_at=datetime.fromtimestamp(int(headers["x-ratelimit-reset"]), UTC),
        )
    except (KeyError, ValueError):
        return None


def _page_number(url: str) -> int | None:
    page = httpx.URL(url).params.get("page")
    return int(page) if page and page.isdigit() else None


def _error_message(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return "no details"
    return str(body.get("message", "no details")) if isinstance(body, dict) else "no details"
