"""Documentation completeness: the scored indicator and the detailed checklist."""

from dataclasses import dataclass

from app.analysis import files as patterns
from app.analysis.files import RepositoryFiles
from app.analysis.readme import ReadmeText
from app.analysis.recommendations import ADVICE
from app.analysis.scoring import IndicatorBuilder, rising
from app.analysis.text import plural
from app.github.models import RepositorySnapshot
from app.schemas import Check, DocumentationItem, Indicator

FULL_README_WORDS = 300
THIN_README_WORDS = 50


@dataclass(frozen=True)
class FileLookup:
    """Result of looking for a file, which a truncated file list can leave open."""

    path: str | None
    conclusive: bool
    reason: str


class FileFinder:
    """Looks for files, and says so when their absence cannot be confirmed."""

    def __init__(self, snapshot: RepositorySnapshot) -> None:
        tree = snapshot.tree
        self._files = RepositoryFiles(tree.value) if tree.value is not None else None
        self._reason = tree.why

    def find(self, pattern: str) -> FileLookup:
        if self._files is None:
            return FileLookup(None, False, self._reason)
        return self._result(self._files.find(pattern))

    def community_file(self, names: tuple[str, ...]) -> FileLookup:
        if self._files is None:
            return FileLookup(None, False, self._reason)
        return self._result(self._files.community_file(names))

    def _result(self, path: str | None) -> FileLookup:
        truncated = self._files is not None and self._files.truncated
        return FileLookup(
            path,
            conclusive=path is not None or not truncated,
            reason="The repository has too many files for GitHub to list, so this could not "
            "be confirmed.",
        )


def check_file(
    builder: IndicatorBuilder,
    check_id: str,
    lookup: FileLookup,
    *,
    missing: str,
    inherited: bool = False,
) -> None:
    """Record a simple "does this file exist" check.

    ``inherited`` means GitHub itself reports the file, which covers defaults that an
    organisation shares from its ``.github`` repository.
    """
    if lookup.path is not None:
        builder.graded(check_id, 1, f"Found {lookup.path}.")
    elif inherited:
        builder.graded(
            check_id, 1, "GitHub reports one, possibly inherited from the owner's defaults."
        )
    elif lookup.conclusive:
        builder.graded(check_id, 0, missing)
    else:
        builder.unknown(check_id, lookup.reason)


def analyse_documentation(snapshot: RepositorySnapshot) -> Indicator:
    builder = IndicatorBuilder("documentation")
    finder = FileFinder(snapshot)
    _check_readme(builder, finder, snapshot)

    profile = snapshot.community.value
    check_file(
        builder,
        "contributing",
        finder.community_file(patterns.CONTRIBUTING),
        missing="No CONTRIBUTING file was found.",
        inherited=profile is not None and profile.contributing,
    )
    check_file(
        builder,
        "code_of_conduct",
        finder.community_file(patterns.CODE_OF_CONDUCT),
        missing="No CODE_OF_CONDUCT file was found.",
        inherited=profile is not None and profile.code_of_conduct,
    )
    check_file(
        builder,
        "security",
        finder.community_file(patterns.SECURITY),
        missing="No SECURITY file was found in this repository.",
    )
    return builder.build()


def _check_readme(
    builder: IndicatorBuilder, finder: FileFinder, snapshot: RepositorySnapshot
) -> None:
    readme = snapshot.readme.value
    if readme is None:
        builder.unknown("readme", snapshot.readme.why)
        builder.unknown("readme_depth", snapshot.readme.why)
    elif readme.path is None:
        builder.graded("readme", 0, "No README was found.")
        builder.graded("readme_depth", 0, "There is no README to assess.")
    else:
        words = ReadmeText(readme.text).word_count
        builder.graded("readme", 1, f"Found {readme.path}.")
        builder.graded(
            "readme_depth",
            rising(words, zero=THIN_README_WORDS, full=FULL_README_WORDS),
            f"The README has about {plural(words, 'word')} of prose.",
        )

    text = ReadmeText(readme.text) if readme is not None else None
    _check_section(
        builder,
        "installation",
        heading=text.installation_heading if text else None,
        files=(finder.find(patterns.INSTALL_PAGE),),
        fallback="The README shows an install command, but no installation heading."
        if text and text.has_install_command
        else None,
        missing="No installation instructions were found.",
        readme_reason=None if text else snapshot.readme.why,
    )
    _check_section(
        builder,
        "usage",
        heading=text.usage_heading if text else None,
        files=(finder.find(patterns.EXAMPLES),),
        fallback="The README contains a code block, but no usage or examples heading."
        if text and text.has_code
        else None,
        missing="No usage examples were found.",
        readme_reason=None if text else snapshot.readme.why,
    )
    docs = finder.find(patterns.DOCS_DIR)
    docs_heading = text.docs_heading if text else None
    general_docs = None
    if docs.path:
        general_docs = f"There is a documentation directory ({docs.path})"
    elif docs_heading:
        general_docs = f"The README has a section called “{docs_heading}”"
    _check_section(
        builder,
        "api_docs",
        heading=text.api_heading if text else None,
        files=(finder.find(patterns.API_PAGE), finder.find(patterns.DOCS_SITE)),
        fallback=f"{general_docs}, but no clear API reference." if general_docs else None,
        missing="No API documentation was found.",
        readme_reason=None if text else snapshot.readme.why,
    )


def _check_section(
    builder: IndicatorBuilder,
    check_id: str,
    *,
    heading: str | None,
    files: tuple[FileLookup, ...],
    fallback: str | None,
    missing: str,
    readme_reason: str | None,
) -> None:
    """Full points for a heading or dedicated file, half for weaker evidence."""
    path = next((lookup.path for lookup in files if lookup.path), None)
    inconclusive = next((lookup.reason for lookup in files if not lookup.conclusive), None)
    if heading is not None:
        builder.graded(check_id, 1, f"The README has a section called “{heading}”.")
    elif path is not None:
        builder.graded(check_id, 1, f"Found {path}.")
    elif fallback is not None:
        builder.graded(check_id, 0.5, fallback)
    elif reason := readme_reason or inconclusive:
        builder.unknown(check_id, reason)
    else:
        builder.graded(check_id, 0, missing)


_CHECKLIST = (
    "readme",
    "contributing",
    "code_of_conduct",
    "security",
    "licence_file",
    "installation",
    "usage",
    "api_docs",
)


def documentation_checklist(
    documentation: Indicator, licence: Indicator
) -> list[DocumentationItem]:
    """The documentation report. The licence file is scored under its own indicator."""
    checks: dict[str, Check] = {c.id: c for c in (*documentation.checks, *licence.checks)}
    items = []
    for check_id in _CHECKLIST:
        check, advice = checks[check_id], ADVICE[check_id]
        needs_work = check.status in {"fail", "partial"}
        items.append(
            DocumentationItem(
                id=check_id,
                label=check.label,
                status=check.status,
                evidence=check.detail,
                why_it_matters=advice.why,
                suggestion=" ".join(advice.steps) if needs_work else None,
            )
        )
    return items
