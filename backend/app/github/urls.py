"""Parsing and validation of GitHub repository addresses."""

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from app.errors import InvalidRepositoryUrl

_OWNER = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9_-]{0,38})")
_NAME = re.compile(r"[A-Za-z0-9._-]{1,100}")
_SSH = re.compile(r"git@github\.com:(?P<path>.+)", re.IGNORECASE)

# First path segments on github.com that are site pages rather than accounts.
_RESERVED = frozenset(
    {
        "about", "apps", "collections", "contact", "customer-stories", "enterprise",
        "events", "explore", "features", "issues", "login", "logout", "marketplace",
        "new", "notifications", "orgs", "pricing", "pulls", "search", "security",
        "settings", "signup", "site", "sponsors", "stars", "topics", "trending", "users",
    }
)  # fmt: skip


@dataclass(frozen=True)
class RepositoryRef:
    owner: str
    name: str

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.name}"

    @property
    def key(self) -> str:
        """Case-insensitive identity, matching how GitHub treats names."""
        return self.full_name.lower()


def make_ref(owner: str, name: str) -> RepositoryRef:
    """Validate an owner and repository name."""
    name = name[:-4] if name.lower().endswith(".git") else name
    if (
        not _OWNER.fullmatch(owner)
        or owner.lower() in _RESERVED
        or not _NAME.fullmatch(name)
        or name in {".", ".."}
    ):
        raise InvalidRepositoryUrl(
            "That is not a valid repository address. Use the form https://github.com/owner/repository."
        )
    return RepositoryRef(owner, name)


def parse_repository_url(raw: str) -> RepositoryRef:
    """Extract the repository from a web URL, SSH address or ``owner/name``.

    Links to pages inside a repository (issues, files and so on) are accepted.
    """
    text = raw.strip()
    if not text:
        raise InvalidRepositoryUrl("Enter a GitHub repository URL.")

    if ssh := _SSH.fullmatch(text):
        path = ssh["path"]
    elif "://" in text or text.lower().startswith(("github.com/", "www.github.com/")):
        path = _path_of_web_url(text if "://" in text else f"https://{text}")
    else:
        path = text
        if path.strip("/").count("/") != 1:
            raise InvalidRepositoryUrl(
                "Enter a full repository address, such as https://github.com/owner/repository."
            )

    segments = [segment for segment in path.split("/") if segment]
    if len(segments) < 2:
        raise InvalidRepositoryUrl(
            "The address is missing a repository name. Use https://github.com/owner/repository."
        )
    return make_ref(segments[0], segments[1])


def _path_of_web_url(url: str) -> str:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as error:
        raise InvalidRepositoryUrl("That address could not be read as a URL.") from error
    if parts.scheme.lower() not in {"http", "https"}:
        raise InvalidRepositoryUrl("Use an https:// address.")
    if parts.username is not None or parts.password is not None:
        raise InvalidRepositoryUrl("Remove the sign-in details from the address and try again.")
    if (parts.hostname or "") not in {"github.com", "www.github.com"} or port not in {
        None,
        80,
        443,
    }:
        raise InvalidRepositoryUrl("Only repositories on github.com are supported.")
    return parts.path
