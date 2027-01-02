import time

import pytest

from app.analysis import files as patterns
from app.analysis.files import RepositoryFiles
from app.analysis.readme import ReadmeText
from app.github.models import FileTree
from tests.conftest import check, score
from tests.fake_github import BASE


def find(pattern: str, *paths: str) -> str | None:
    return RepositoryFiles(FileTree(paths, truncated=False)).find(pattern)


def test_complete_documentation_scores_full_marks(analyse) -> None:
    report = analyse()
    assert score(report, "documentation") == 100
    assert all(item.suggestion is None for item in report.documentation)


def test_missing_documentation_is_explained(github, analyse) -> None:
    github.set_tree(["main.py"])
    github.fail(f"{BASE}/readme", 404)
    github.routes[BASE]["license"] = None
    report = analyse()
    assert score(report, "documentation") == 0
    assert len(report.documentation) == 8
    for item in report.documentation:
        assert item.status == "fail"
        assert item.suggestion
        assert item.why_it_matters


def test_thin_readme_gets_partial_credit(github, analyse) -> None:
    text = "# Widget\n\n" + "word " * 175 + "\n\n```\npip install widget\n```\n"
    github.routes[f"{BASE}/readme"] = github.readme(text)
    report = analyse()
    assert check(report, "readme_depth").status == "partial"
    assert check(report, "installation").points == 9
    assert check(report, "usage").points == 8.5
    assert check(report, "api_docs").status == "fail"


def test_truncated_file_list_is_unknown_not_missing(github, analyse) -> None:
    github.set_tree(["README.md"], truncated=True)
    report = analyse()
    assert check(report, "contributing").status == "unknown"
    assert check(report, "ci").status == "unknown"
    assert "contributing" not in {r.id for r in report.recommendations}
    assert any("too many files" in gap.reason for gap in report.data_gaps)


def test_top_level_files_are_found_in_a_truncated_list(github, analyse) -> None:
    github.set_tree([".github/workflows/ci.yml", "a/b.py"], truncated=True)
    github.top_level = ["LICENSE", "README.md", "pyproject.toml"]
    report = analyse()
    assert check(report, "manifest").status == "pass"
    assert check(report, "gitignore").status == "unknown"


def test_files_inherited_from_the_organisation_count(github, analyse) -> None:
    github.set_tree(["README.md"])
    files = github.routes[f"{BASE}/community/profile"]["files"]
    files["contributing"] = {"html_url": "https://github.com/acme/.github"}
    report = analyse()
    assert check(report, "contributing").status == "pass"
    assert "inherited" in check(report, "contributing").detail
    assert check(report, "code_of_conduct").status == "fail"


def test_unavailable_readme_is_unknown(github, analyse) -> None:
    github.fail(f"{BASE}/readme", 500)
    report = analyse()
    assert check(report, "readme").status == "unknown"
    assert check(report, "installation").status == "unknown"
    assert score(report, "documentation") is None, "under half the points could be assessed"


@pytest.mark.parametrize(
    "text",
    [
        "Widget\n======\n\nInstallation\n------------\n",
        "# W\n### Installing the CLI ###\n",
        "= W\n\n== Getting Started\n",
        "<h1>W</h1><h2 align='center'>⚙️ Setup</h2>",
        "# W\n## [Install](#install)\n",
        "## Installation\n",
    ],
)
def test_recognises_heading_styles(text: str) -> None:
    assert ReadmeText(text).installation_heading


def test_ignores_comments_in_code_and_the_title() -> None:
    assert ReadmeText("# W\n```sh\n# install it\n```\n").installation_heading is None
    assert ReadmeText("# My Example API\n\n## Licence\n").usage_heading is None


def test_headings_must_be_about_usage_or_the_api() -> None:
    text = ReadmeText("# W\n\n## Built using\n\n## Documentation\n")
    assert (text.usage_heading, text.api_heading) == (None, None)
    assert text.docs_heading == "Documentation"
    assert ReadmeText("# W\n\n## Using the widget\n").usage_heading == "Using the widget"


def test_general_documentation_heading_gets_half(github, analyse) -> None:
    github.routes[f"{BASE}/readme"] = github.readme("# W\n\n## Documentation\n\nSee the wiki.\n")
    assert check(analyse(), "api_docs").points == 6.5


@pytest.mark.parametrize(
    ("files", "status"),
    [(["pyproject.toml"], "unknown"), (["ruff.toml", "pyproject.toml"], "pass"), ([], "fail")],
)
def test_code_style_may_be_out_of_sight(github, analyse, files, status) -> None:
    github.set_tree(["README.md", *files])
    assert check(analyse(), "code_style").status == status


def test_cleans_up_headings() -> None:
    text = "## Usage ##\n\n## [Setup](docs/a_(b).md)\n\n<h2 align='center'><b>API</b></h2>\n"
    assert ReadmeText(text).headings == ["Usage", "Setup", "API"]


@pytest.mark.parametrize(
    "unit", ["[", "<", "`", "~", "#", "# ", "# \t", "<h1>", "<h1 ", "[a](", "[a]((b)", "a ", "\n"]
)
def test_hostile_readme_is_read_quickly(unit: str) -> None:
    """A pattern that rescans its input would take minutes here and block the server."""
    readme = ReadmeText("# a" + unit * (200_000 // len(unit)) + "!")
    started = time.perf_counter()
    _ = readme.headings, readme.word_count, readme.has_code, readme.has_install_command
    assert time.perf_counter() - started < 2


def test_word_count_ignores_code_and_links() -> None:
    text = "One two [three](https://x.example/a-b) https://y.example\n```\nfour five\n```\n"
    assert ReadmeText(text).word_count == 3


@pytest.mark.parametrize(
    ("pattern", "path"),
    [
        (patterns.LICENCE_FILE, "LICENSE"),
        (patterns.LICENCE_FILE, "LICENSE-MIT"),
        (patterns.LICENCE_FILE, "Licence.txt"),
        (patterns.LICENCE_FILE, "COPYING"),
        (patterns.TESTS, "src/a/__tests__/a.ts"),
        (patterns.TESTS, "pkg/store_test.go"),
        (patterns.TESTS, "src/App.test.tsx"),
        (patterns.TESTS, "src/MyApp.Tests/AppFacts.cs"),
        (patterns.TESTS, "MyApp.UnitTests/A.cs"),
        (patterns.TESTS, "MyAppTests/LoginTests.swift"),
        (patterns.MANIFEST, "src/MyApp/MyApp.csproj"),
        (patterns.MANIFEST, "packages/core/package.json"),
        (patterns.CI, ".github/workflows/test.yaml"),
        (patterns.MANIFEST, "backend/pyproject.toml"),
        (patterns.MANIFEST, "Cargo.toml"),
        (patterns.ISSUE_TEMPLATE, ".github/ISSUE_TEMPLATE/bug.md"),
        (patterns.ISSUE_TEMPLATE, "ISSUE_TEMPLATE.md"),
        (patterns.PULL_TEMPLATE, ".github/pull_request_template.md"),
        (patterns.CHANGELOG, "CHANGES.rst"),
        (patterns.EXAMPLES, "docs/guide/index.md"),
        (patterns.EXAMPLES, "docs/tutorial.rst"),
        (patterns.DOCS_DIR, "doc/manual.adoc"),
        (patterns.API_PAGE, "docs/reference/index.md"),
        (patterns.API_PAGE, "spec/openapi.yaml"),
        (patterns.INSTALL_PAGE, "docs/en/getting-started.md"),
    ],
)
def test_recognises_conventional_files(pattern: str, path: str) -> None:
    assert find(pattern, path) == path


@pytest.mark.parametrize(
    ("pattern", "path"),
    [
        (patterns.LICENCE_FILE, "vendor/LICENSE"),
        (patterns.LICENCE_FILE, "licenses.py"),
        (patterns.TESTS, "src/latest.py"),
        (patterns.TESTS, "src/contest/main.py"),
        (patterns.TESTS, "releases/app.latest/main.cs"),
        (patterns.MANIFEST, "examples/demo/package.json"),
        (patterns.CI, ".github/workflows/README.md"),
        (patterns.ISSUE_TEMPLATE, ".github/ISSUE_TEMPLATE/config.yml"),
        (patterns.API_PAGE, "src/api/main.py"),
        (patterns.DOCS_DIR, "doc/man_docs.go"),
        (patterns.EXAMPLES, "docs/guide/theme.css"),
    ],
)
def test_ignores_lookalikes(pattern: str, path: str) -> None:
    assert find(pattern, path) is None


def test_prefers_the_shallowest_match() -> None:
    assert find(patterns.MANIFEST, "web/package.json", "package.json") == "package.json"
