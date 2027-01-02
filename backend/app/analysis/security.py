"""Security practices, as far as a repository's files show them."""

from app.analysis import files as patterns
from app.analysis.documentation import FileFinder, check_file
from app.analysis.scoring import IndicatorBuilder
from app.github.models import RepositorySnapshot
from app.schemas import Indicator


def analyse_security(snapshot: RepositorySnapshot) -> Indicator:
    builder = IndicatorBuilder("security")
    finder = FileFinder(snapshot)

    policy = finder.community_file(patterns.SECURITY)
    shared = snapshot.shared_security_policy
    if policy.path is None and shared is not None and shared.value is None:
        builder.unknown("security", shared.why)
    elif policy.path is None and shared is not None and shared.value:
        builder.graded("security", 1, "The owner shares one from their .github repository.")
    else:
        check_file(builder, "security", policy, missing="No SECURITY file was found.")

    updates = finder.find(patterns.DEPENDENCY_UPDATES)
    manifest = finder.find(patterns.MANIFEST)
    if updates.path is None and manifest.path is None and manifest.conclusive:
        builder.not_applicable(
            "dependency_updates", "No dependency manifest was found, so there is nothing to update."
        )
    else:
        check_file(
            builder,
            "dependency_updates",
            updates,
            missing="No Dependabot or Renovate configuration was found.",
        )

    scanning = finder.find(patterns.SECURITY_SCANNING)
    if scanning.path is not None or not scanning.conclusive:
        check_file(builder, "security_scanning", scanning, missing="")
    else:
        builder.unknown(
            "security_scanning",
            "No scanning workflow was found. Scanning that is turned on in GitHub's settings is "
            "not visible to RepoLens.",
        )
    return builder.build()
