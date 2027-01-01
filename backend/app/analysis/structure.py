"""Licence and repository organisation indicators."""

from app.analysis import files as patterns
from app.analysis.documentation import FileFinder, check_file
from app.analysis.readme import ReadmeText
from app.analysis.scoring import IndicatorBuilder
from app.analysis.text import plural
from app.github.models import RepositorySnapshot
from app.schemas import Indicator


def analyse_licence(snapshot: RepositorySnapshot) -> Indicator:
    builder = IndicatorBuilder("licence")
    licence = snapshot.repository.licence
    lookup = FileFinder(snapshot).find(patterns.LICENCE_FILE)

    if licence is not None and lookup.path is None:
        builder.graded("licence_file", 1, "GitHub reports a licence file.")
    else:
        check_file(builder, "licence_file", lookup, missing="No licence file was found.")

    if licence is not None and licence.spdx_id is not None:
        builder.graded(
            "licence_recognised", 1, f"GitHub recognises it as {licence.name} ({licence.spdx_id})."
        )
    elif licence is not None or lookup.path is not None:
        builder.graded(
            "licence_recognised", 0, "GitHub could not match the licence text to a known licence."
        )
    elif lookup.conclusive:
        builder.graded("licence_recognised", 0, "There is no licence to recognise.")
    else:
        builder.unknown("licence_recognised", lookup.reason)

    readme = snapshot.readme.value
    if readme is None:
        builder.unknown("licence_in_readme", snapshot.readme.why)
    else:
        builder.passed_if(
            "licence_in_readme",
            ReadmeText(readme.text).mentions_licence,
            "The README mentions the licence.",
            "The README does not mention a licence.",
        )
    return builder.build()


def analyse_organisation(snapshot: RepositorySnapshot) -> Indicator:
    builder = IndicatorBuilder("organisation")
    finder = FileFinder(snapshot)
    for check_id, pattern, missing in (
        ("ci", patterns.CI, "No CI configuration was found."),
        ("tests", patterns.TESTS, "No test files were found."),
        ("manifest", patterns.MANIFEST, "No recognised package or build manifest was found."),
        ("code_style", patterns.CODE_STYLE, "No formatter, linter or editor settings were found."),
        ("gitignore", patterns.GITIGNORE, "No .gitignore file was found."),
    ):
        check_file(builder, check_id, finder.find(pattern), missing=missing)

    changelog = finder.find(patterns.CHANGELOG)
    releases = snapshot.releases
    if changelog.path is None and releases.value is not None and releases.value.items:
        builder.graded("change_history", 1, "Changes are published as GitHub releases.")
    elif changelog.path is None and releases.value is None:
        builder.unknown("change_history", releases.why)
    else:
        check_file(
            builder,
            "change_history",
            changelog,
            missing="No changelog or GitHub release was found.",
        )

    repository = snapshot.repository
    has_description = repository.description is not None
    topics = len(repository.topics)
    builder.graded(
        "discoverability",
        0.5 * has_description + 0.5 * bool(topics),
        f"{'Has a' if has_description else 'No'} description, and "
        f"{plural(topics, 'topic') if topics else 'no topics'}.",
    )
    return builder.build()
