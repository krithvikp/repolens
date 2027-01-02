"""Recognising conventional files in a repository's file list."""

import re
from collections.abc import Iterable
from functools import cached_property

from app.github.models import FileTree

# GitHub looks for community files in these three directories.
COMMUNITY_DIRS = ("", ".github/", "docs/")
_DOC_SUFFIX = r"(?:\.(?:md|markdown|mdx|rst|txt|adoc|asciidoc|org))?"


class RepositoryFiles:
    """Case-insensitive queries over a file tree."""

    def __init__(self, tree: FileTree) -> None:
        self.truncated = tree.truncated
        self._paths = tree.paths

    @cached_property
    def _lowered(self) -> list[tuple[str, str]]:
        return [(path.lower(), path) for path in self._paths]

    def find(self, pattern: str) -> str | None:
        """The shallowest path that fully matches ``pattern``."""
        regex = re.compile(pattern)
        matches = (path for lowered, path in self._lowered if regex.fullmatch(lowered))
        return min(matches, key=lambda path: (path.count("/"), len(path), path), default=None)

    def community_file(self, names: Iterable[str]) -> str | None:
        """A document such as CONTRIBUTING, in a place GitHub recognises."""
        directories = "|".join(re.escape(d) for d in COMMUNITY_DIRS)
        return self.find(f"(?:{directories})(?:{'|'.join(names)}){_DOC_SUFFIX}")


CONTRIBUTING = ("contributing",)
CODE_OF_CONDUCT = ("code[_-]of[_-]conduct",)
SECURITY = ("security",)

LICENCE_FILE = r"(?:licen[cs]e|copying|unlicense)(?:[-_.][\w.-]+)?"
CHANGELOG = rf"(?:docs/)?(?:change[-_]?log|changes|history|news|releases?){_DOC_SUFFIX}"

INSTALL_PAGE = rf"(?:.*/)?(?:docs?|documentation|website)/(?:.*/)?(?:install\w*|getting[-_]started){_DOC_SUFFIX}|install{_DOC_SUFFIX}"
_DOCUMENT = r"\.(?:md|markdown|mdx|rst|txt|adoc|asciidoc|org|html|ipynb)"
EXAMPLES = (
    r"(?:docs?/)?(?:examples?|samples?|demos?)/.+"
    rf"|(?:docs?|documentation)/(?:.*/)?(?:guides?|tutorials?|quick[-_]?start)(?:/.+)?{_DOCUMENT}"
)
API_PAGE = (
    rf"(?:.*/)?(?:docs?|documentation)/(?:.*/)?(?:api|reference)(?:/.+|[\w-]*{_DOC_SUFFIX})"
    r"|(?:.*/)?(?:openapi|swagger)\.(?:json|ya?ml)"
)
DOCS_SITE = (
    r"mkdocs\.ya?ml|\.?readthedocs\.ya?ml|(?:docs?/)(?:source/)?conf\.py"
    r"|(?:docs/|website/)?docusaurus\.config\.[cm]?[jt]s|docs/\.vitepress/.+|typedoc\.json"
)
# Documents only: in Go projects, for one, "doc" is often a package of source code.
DOCS_DIR = rf"(?:docs?|documentation)/.+{_DOCUMENT}"

CI = (
    r"\.github/workflows/[^/]+\.ya?ml|\.gitlab-ci\.yml|\.travis\.yml|azure-pipelines\.ya?ml"
    r"|\.circleci/config\.yml|jenkinsfile|\.appveyor\.yml|appveyor\.yml|\.cirrus\.yml"
    r"|\.buildkite/.+|\.drone\.yml|bitbucket-pipelines\.yml|\.woodpecker(?:\.ya?ml|/.+)"
)
TESTS = (
    r"(?:.*/)?(?:tests?|specs?|__tests__|testing|e2e)/.+"
    # .NET projects such as MyApp.Tests, and Xcode targets such as MyAppTests.
    r"|(?:.*/)?[^/]+\.(?:unit|integration|functional|acceptance|e2e)?tests?/.+"
    r"|(?:.*/)?[^/]+tests/(?:.*/)?[^/]+tests\.swift"
    r"|(?:.*/)?(?:test_[^/]+|[^/]+_(?:test|spec)|[^/]+\.(?:test|spec))\.\w+"
)
MANIFEST = (
    # At the top, one directory down, or in a member of a monorepo.
    r"(?:[^/]+/|(?:packages|apps|services|libs|crates|modules|projects|src)/[^/]+/)?"
    r"(?:package\.json|pyproject\.toml|setup\.(?:py|cfg)|requirements[\w.-]*\.txt"
    r"|pipfile|environment\.ya?ml|cargo\.toml|go\.mod|pom\.xml|build\.gradle(?:\.kts)?|gemfile"
    r"|[^/]+\.gemspec|composer\.json|mix\.exs|pubspec\.ya?ml|package\.swift"
    r"|cmakelists\.txt|meson\.build|makefile|configure\.ac|build\.zig|deno\.jsonc?|build\.sbt"
    r"|description|[^/]+\.cabal|module\.bazel|workspace|dune-project|project\.toml|[^/]+\.podspec)"
    r"|(?:.*/)?[^/]+\.(?:csproj|fsproj|vbproj|slnx?)"
)
CODE_STYLE = (
    r"(?:[^/]+/)?(?:\.editorconfig|\.prettierrc(?:\.\w+)?|prettier\.config\.\w+|\.eslintrc(?:\.\w+)?"
    r"|eslint\.config\.\w+|biome\.jsonc?|\.?ruff\.toml|\.flake8|\.pylintrc|tox\.ini"
    r"|\.pre-commit-config\.ya?ml|\.?rustfmt\.toml|\.?clippy\.toml|\.golangci\.(?:ya?ml|toml|json)"
    r"|\.rubocop\.yml|\.clang-format|\.clang-tidy|\.stylelintrc(?:\.\w+)?|checkstyle\.xml"
    r"|\.php-cs-fixer(?:\.dist)?\.php|phpcs\.xml(?:\.dist)?|\.swiftlint\.yml|\.scalafmt\.conf"
    r"|\.credo\.exs|\.formatter\.exs)"
)
# These can hold formatter and linter settings, but RepoLens only reads file names.
MAY_HOLD_CODE_STYLE = r"pyproject\.toml|setup\.cfg|package\.json"
DEPENDENCY_UPDATES = (
    r"\.github/dependabot\.ya?ml|(?:\.github/|\.gitlab/)?renovate\.json5?|\.renovaterc(?:\.json5?)?"
)
SECURITY_SCANNING = (
    r"\.github/workflows/(?:[^/]*[-_.])?(?:codeql|code[-_]?scanning|scorecards?|semgrep|snyk|trivy"
    r"|zizmor|bandit|gosec|security)(?:[-_.][^/]*)?\.ya?ml"
    r"|\.semgrep\.ya?ml|\.snyk|sonar-project\.properties"
)
GITIGNORE = r"\.gitignore"
ISSUE_TEMPLATE = (
    r"(?:\.github/|docs/)?issue_template(?:\.\w+)?"
    r"|(?:\.github/|docs/)?issue_template/(?!config\.ya?ml)[^/]+\.(?:md|ya?ml)"
)
PULL_TEMPLATE = (
    r"(?:\.github/|docs/)?pull_request_template(?:\.\w+)?"
    r"|(?:\.github/|docs/)?pull_request_template/[^/]+\.md"
)
