"""An in-memory stand-in for the GitHub API, with invented but realistic data."""

import base64
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from app.schemas import AnalysisReport, ScoreRecord

NOW = datetime(2026, 6, 15, 12, tzinfo=UTC)
BASE = "/repos/acme/widget"

README = """# Widget

{filler}

## Installation

```bash
pip install widget
```

## Usage

```python
# Not a heading
import widget
```

## API reference

See the docs.

## Licence

MIT
""".format(filler="Widget helps teams keep their parts in order. " * 45)


def stamp(days_ago: float) -> str:
    return (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def user(login: str) -> dict[str, Any]:
    kind = "Bot" if login.endswith("[bot]") else "User"
    return {"login": login, "type": kind, "html_url": f"https://github.com/{login}"}


def issue(number: int, opened: float, **overrides: Any) -> dict[str, Any]:
    """An issue opened some days ago. Pass ``closed`` as days ago to close it."""
    closed = overrides.pop("closed", None)
    return {
        "number": number,
        "title": f"Issue {number}",
        "html_url": f"https://github.com/acme/widget/issues/{number}",
        "state": "open" if closed is None else "closed",
        "created_at": stamp(opened),
        "updated_at": stamp(overrides.pop("updated", closed if closed is not None else opened)),
        "closed_at": None if closed is None else stamp(closed),
        "comments": 1,
        "user": user(overrides.pop("author", f"reporter{number}")),
        "author_association": "NONE",
        **overrides,
    }


def pull(number: int, opened: float, **overrides: Any) -> dict[str, Any]:
    """A pull request, merged a day after opening unless ``state`` is open."""
    is_open = overrides.get("state") == "open"
    return {
        "number": number,
        "state": "closed",
        "created_at": stamp(opened),
        "closed_at": None if is_open else stamp(opened - 1),
        "merged_at": None if is_open else stamp(opened - 1),
        "user": user(overrides.pop("author", f"dev{number % 6}")),
        "author_association": "CONTRIBUTOR",
        **overrides,
    }


def commit(author: str | None, days_ago: float, name: str = "Someone") -> dict[str, Any]:
    return {
        "author": user(author) if author else None,
        "commit": {"author": {"name": name}, "committer": {"date": stamp(days_ago)}},
    }


def weeks(active: bool) -> list[dict[str, int]]:
    """Weekly statistics for the last 60 weeks."""
    return [
        {"w": int((NOW - timedelta(weeks=n)).timestamp()), "a": 0, "d": 0, "c": int(active)}
        for n in range(60, -1, -1)
    ]


HEALTHY_TREE = [
    "README.md",
    "LICENSE",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CHANGELOG.md",
    ".gitignore",
    ".editorconfig",
    "pyproject.toml",
    ".github/CODE_OF_CONDUCT.md",
    ".github/dependabot.yml",
    ".github/workflows/ci.yml",
    ".github/workflows/codeql.yml",
    ".github/ISSUE_TEMPLATE/bug.yml",
    ".github/PULL_REQUEST_TEMPLATE.md",
    "src/widget/__init__.py",
    "tests/test_widget.py",
]


class FakeGitHub:
    """Serves a healthy repository. Change ``routes`` to describe another."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.remaining = 4000
        self.headers: dict[str, dict[str, str]] = {}
        self.routes: dict[str, Any] = {
            BASE: {
                "name": "widget",
                "owner": user("acme"),
                "private": False,
                "visibility": "public",
                "html_url": "https://github.com/acme/widget",
                "description": "Keeps parts in order",
                "homepage": "",
                "language": "Python",
                "topics": ["inventory", "parts"],
                "created_at": stamp(1500),
                "updated_at": stamp(1),
                "pushed_at": stamp(2),
                "license": {"name": "MIT License", "spdx_id": "MIT"},
                "stargazers_count": 1234,
                "forks_count": 56,
                "open_issues_count": 8,
                "default_branch": "main",
                "archived": False,
                "fork": False,
                "has_issues": True,
                "has_discussions": False,
            },
            f"{BASE}/readme": self.readme(README),
            f"{BASE}/community/profile": {
                "files": {
                    "code_of_conduct": None,
                    "code_of_conduct_file": None,
                    "contributing": None,
                    "issue_template": None,
                    "pull_request_template": None,
                }
            },
            f"{BASE}/contributors": [
                {**user("ana"), "contributions": 50},
                {**user("ben"), "contributions": 30},
                {**user("cho"), "contributions": 20},
                {**user("dependabot[bot]"), "contributions": 400},
            ],
            f"{BASE}/stats/contributors": [
                {"author": user("ana"), "weeks": weeks(True)},
                {"author": user("ben"), "weeks": weeks(True)},
                {"author": user("cho"), "weeks": weeks(False)},
            ],
            f"{BASE}/stats/participation": {"all": [3] * 52, "owner": [0] * 52},
            f"{BASE}/commits": [
                *(commit(name, 2) for name in ("ana", "ben", "cho", "dev1", "dependabot[bot]")),
                commit(None, 5, name="Dana"),
                commit("ana", 400),
            ],
            f"{BASE}/pulls/comments": [
                {
                    "user": user(name),
                    "pull_request_url": f"https://api.github.com{BASE}/pulls/{n}",
                    "created_at": stamp(n),
                }
                for n, name in enumerate(("ana", "ben", "ben", "helper[bot]"), start=1)
            ],
            f"{BASE}/releases": [
                {"tag_name": "v2.0.0", "published_at": stamp(40), "draft": False},
                {"tag_name": "v3.0.0", "published_at": None, "draft": True},
            ],
        }
        self.top_level: list[str] = []
        self.set_tree(HEALTHY_TREE)
        self.issues = [
            *(issue(n, 40 + n, closed=30) for n in range(1, 11)),
            issue(11, 50, comments=0),
            issue(12, 3, comments=0),
            issue(13, 500, updated=400, title="An old problem"),
            *(issue(n, 20, updated=5) for n in (14, 15, 16)),
        ]
        self.pulls = [
            *(pull(n, 20 + n) for n in range(20, 32)),
            pull(33, 2, state="open"),
            pull(34, 60, state="open", author="renovate[bot]"),
        ]

    @staticmethod
    def readme(text: str) -> dict[str, str]:
        return {"path": "README.md", "content": base64.encodebytes(text.encode()).decode()}

    def set_tree(self, paths: list[str], *, truncated: bool = False) -> None:
        self.routes[f"{BASE}/git/trees/HEAD"] = {
            "tree": [{"path": p, "type": "blob"} for p in paths],
            "truncated": truncated,
        }

    def fail(self, path: str, status: int, message: str = "Nope") -> None:
        self.routes[path] = httpx.Response(status, json={"message": message})

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path, query = request.url.path, request.url.params
        headers = {
            "x-ratelimit-remaining": str(self.remaining),
            "x-ratelimit-limit": "5000",
            "x-ratelimit-reset": str(int((NOW + timedelta(hours=1)).timestamp())),
            **self.headers.get(path, {}),
        }
        if path == f"{BASE}/git/trees/HEAD" and "recursive" not in query:
            top = [{"path": p, "type": "blob"} for p in self.top_level]
            return httpx.Response(200, json={"tree": top, "truncated": False}, headers=headers)
        if path in self.routes:
            result = self.routes[path]
            if isinstance(result, Exception):
                raise result
            if isinstance(result, httpx.Response):
                result.headers.update({k: v for k, v in headers.items() if k not in result.headers})
                return result
            return httpx.Response(200, json=deepcopy(result), headers=headers)
        if path == f"{BASE}/issues":
            items = self._select(self.issues, query)
            # GitHub mixes pull requests into this list.
            mixed = [{**issue(900, 1), "pull_request": {}}, *items]
            return httpx.Response(200, json=mixed, headers=headers)
        if path == f"{BASE}/pulls":
            return httpx.Response(200, json=self._select(self.pulls, query), headers=headers)
        if path == "/search/issues":
            return httpx.Response(200, json=self._search(query), headers=headers)
        return httpx.Response(404, json={"message": "Not Found"}, headers=headers)

    def _search(self, query: httpx.QueryParams) -> dict[str, Any]:
        """Understands the qualifiers that the collector uses, and no others."""
        terms = query["q"].split()
        assert terms.pop(0) == "repo:acme/widget"
        pulls = [
            {**p, "merged_at": None, "pull_request": {"merged_at": p["merged_at"]}}
            for p in self.pulls
        ]
        items = {"is:issue": self.issues, "is:pr": pulls}[terms.pop(0)]
        for term in terms:
            name, value = term.split(":", 1)
            if name == "is":
                items = [i for i in items if i["state"] == value]
            else:
                assert value.startswith("<")
                items = [i for i in items if i[f"{name}_at"] < value[1:]]
        items = sorted(items, key=lambda i: i["created_at"], reverse=query["order"] == "desc")
        return {"total_count": len(items), "incomplete_results": False, "items": items[:100]}

    @staticmethod
    def _select(items: list[dict[str, Any]], query: httpx.QueryParams) -> list[dict[str, Any]]:
        chosen = [i for i in items if query["state"] in ("all", i["state"])]
        return sorted(
            chosen, key=lambda i: i["created_at"], reverse=query.get("direction") != "asc"
        )[:100]

    def http(self, **options: Any) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url="https://api.github.com",
            transport=httpx.MockTransport(self.handle),
            follow_redirects=True,
            **options,
        )


class MemoryStore:
    """A ReportStore that keeps reports in a dictionary."""

    def __init__(self) -> None:
        self.reports: dict[str, AnalysisReport] = {}
        self.scores: dict[str, list[ScoreRecord]] = {}

    def load(self, key: str) -> AnalysisReport | None:
        return self.reports.get(key)

    def save(self, key: str, report: AnalysisReport) -> None:
        self.reports[key] = report

    def record(self, key: str, record: ScoreRecord) -> None:
        self.scores.setdefault(key, []).append(record)

    def history(self, key: str) -> list[ScoreRecord]:
        return self.scores.get(key, [])

    def delete(self, key: str) -> None:
        self.reports.pop(key, None)
        self.scores.pop(key, None)

    def close(self) -> None:
        pass
