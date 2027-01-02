"""Security practices."""

import pytest

from app.analysis import files as patterns
from app.analysis.files import RepositoryFiles
from app.github.models import FileTree
from tests.conftest import check, score
from tests.fake_github import HEALTHY_TREE

SHARED = "/repos/acme/.github"


def without(*names: str) -> list[str]:
    return [p for p in HEALTHY_TREE if not any(n in p for n in names)]


def share_policy(github, **repository) -> None:
    github.routes[SHARED] = {"private": False, "visibility": "public", **repository}
    github.routes[f"{SHARED}/git/trees/HEAD"] = {
        "tree": [{"path": "SECURITY.md", "type": "blob"}],
        "truncated": False,
    }


def test_healthy_repository(github, analyse) -> None:
    assert score(analyse(), "security") == 100
    assert not [r for r in github.requests if r.url.path.startswith(SHARED)]


def test_missing_practices(github, analyse) -> None:
    github.set_tree(without("SECURITY", "dependabot", "codeql"))
    report = analyse()
    assert score(report, "security") == 0
    assert check(report, "security_scanning").status == "unknown", "it may be on in the settings"
    advice = {r.id for r in report.recommendations}
    assert {"security", "dependency_updates"} <= advice
    assert "security_scanning" not in advice


def test_policy_shared_by_the_owner_counts(github, analyse) -> None:
    github.set_tree(without("SECURITY"))
    share_policy(github)
    report = analyse()
    assert check(report, "security").status == "pass"
    assert next(d for d in report.documentation if d.id == "security").status == "pass"


def test_private_defaults_are_never_used(github, analyse) -> None:
    github.set_tree(without("SECURITY"))
    share_policy(github, private=True, visibility="private")
    assert check(analyse(), "security").status == "fail"
    assert not [r for r in github.requests if r.url.path.startswith(f"{SHARED}/")]


def test_unreadable_defaults_are_unknown(github, analyse) -> None:
    github.set_tree(without("SECURITY"))
    github.fail(SHARED, 500)
    assert check(analyse(), "security").status == "unknown"


def test_nothing_to_update_without_a_manifest(github, analyse) -> None:
    github.set_tree(["README.md", "SECURITY.md"])
    report = analyse()
    assert check(report, "dependency_updates").status == "not_applicable"
    assert score(report, "security") == 100


@pytest.mark.parametrize(
    ("pattern", "path", "found"),
    [
        (patterns.DEPENDENCY_UPDATES, ".github/renovate.json5", True),
        (patterns.DEPENDENCY_UPDATES, ".renovaterc", True),
        (patterns.DEPENDENCY_UPDATES, "docs/dependabot.yml", False),
        (patterns.SECURITY_SCANNING, ".github/workflows/codeql-analysis.yml", True),
        (patterns.SECURITY_SCANNING, ".github/workflows/ossf-scorecard.yaml", True),
        (patterns.SECURITY_SCANNING, ".github/workflows/insecurity.yml", False),
        (patterns.SECURITY_SCANNING, ".github/workflows/ci.yml", False),
    ],
)
def test_patterns(pattern: str, path: str, found: bool) -> None:
    assert (RepositoryFiles(FileTree((path,), False)).find(pattern) is not None) is found
