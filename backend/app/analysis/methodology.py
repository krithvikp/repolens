"""The documented scoring methodology. The single source for weights and points.

Analysers record results against these definitions, the API serves them, and a test
keeps the generated ``docs/METHODOLOGY.md`` in step. Thresholds are editorial judgements about
healthy projects, not industry standards.
"""

from dataclasses import dataclass

from app.schemas import CheckMethod, IndicatorMethod, Methodology


@dataclass(frozen=True)
class CheckRule:
    label: str
    max_points: float
    rule: str


@dataclass(frozen=True)
class IndicatorRule:
    id: str
    label: str
    weight: int
    summary: str
    checks: dict[str, CheckRule]
    limitations: tuple[str, ...]


SCORING_RULES = (
    "Every indicator is a list of checks worth 100 points in total.",
    "A check that could not be assessed is left out. It never counts as zero.",
    "An indicator gets no score if less than half of its points could be assessed.",
    "The overall score is the weighted mean of the scored indicators. It is not shown if "
    "they carry less than half of the total weight.",
    "Bots are left out of contributor and community measures: accounts that GitHub marks as bots, "
    "and a few well-known automation accounts, including AI coding agents.",
    "Thresholds are RepoLens's own judgement about healthy projects, not an industry standard.",
)

_RULES = (
    IndicatorRule(
        id="documentation",
        label="Documentation",
        weight=15,
        summary="Whether a newcomer can install, use and contribute to the project.",
        checks={
            "readme": CheckRule("README", 20, "A README exists."),
            "readme_depth": CheckRule(
                "README depth",
                10,
                "Full points from 300 words, none at 50 words or fewer, in proportion between.",
            ),
            "installation": CheckRule(
                "Installation instructions",
                18,
                "Full points for an installation heading in the README or an installation page. "
                "Half for an install command without a heading.",
            ),
            "usage": CheckRule(
                "Usage examples",
                17,
                "Full points for a usage heading in the README, a guide or tutorial in docs, or an "
                "examples directory. Half for a code block without a heading.",
            ),
            "api_docs": CheckRule(
                "API documentation",
                13,
                "Full points for an API or reference heading, an API page, an OpenAPI file or a "
                "documentation site configuration. Half for a docs directory or a general "
                "documentation heading.",
            ),
            "contributing": CheckRule("Contribution guide", 15, "A CONTRIBUTING file exists."),
            "code_of_conduct": CheckRule("Code of conduct", 7, "A CODE_OF_CONDUCT file exists."),
        },
        limitations=(
            "Checks whether documentation exists, not whether it is accurate or well written.",
            "README sections are recognised from English headings.",
            "Documentation hosted outside the repository is not inspected.",
        ),
    ),
    IndicatorRule(
        id="maintenance",
        label="Maintenance activity",
        weight=20,
        summary="Whether changes are still being made, merged and released.",
        checks={
            "last_commit": CheckRule(
                "Latest commit",
                30,
                "Latest default-branch commit within 30 days: full. 90 days: three quarters. "
                "180 days: half. 365 days: a quarter. Older: none.",
            ),
            "commit_rhythm": CheckRule(
                "Commit rhythm",
                25,
                "Share of the last thirteen 4-week periods that contain a commit. Periods before "
                "the repository existed are left out. Needs at least 3.",
            ),
            "pull_resolution": CheckRule(
                "Pull requests resolved",
                25,
                "Share of sampled pull requests older than 14 days that were merged or closed. "
                "None at 30%, full at 90%. Needs at least 5.",
            ),
            "release": CheckRule(
                "Latest release",
                10,
                "Latest GitHub release within 180 days: full. 365 days: half. Older: none. Not "
                "scored without GitHub releases.",
            ),
            "not_archived": CheckRule(
                "Accepting changes", 10, "The owner has not archived the repository."
            ),
        },
        limitations=(
            "A finished, stable project can be healthy with few commits.",
            "Work on other branches or outside GitHub is not counted.",
            "Projects may publish releases through a package registry only.",
        ),
    ),
    IndicatorRule(
        id="issues",
        label="Issue management",
        weight=15,
        summary="Whether reported problems get answered and resolved.",
        checks={
            "resolution": CheckRule(
                "Issues resolved",
                40,
                "Share of the most recent issues older than 30 days that are closed. None at "
                "10%, full at 70%. Needs at least 5.",
            ),
            "response": CheckRule(
                "Issues answered",
                30,
                "Share of the most recent issues older than 14 days that are open with no "
                "comments. Full at 10%, none at 50%. Needs at least 5.",
            ),
            "long_standing": CheckRule(
                "Long-standing issues",
                30,
                "Share of open issues over a year old with no update in 180 days. Full at 10%, "
                "none at 60%. Needs at least 5.",
            ),
        },
        limitations=(
            "Shares come from a sample: the latest 100 issues and pull requests together and, in "
            "busy projects, the latest 100 issues older than 30 days.",
            "A comment from anyone, including a bot, counts as an answer.",
            "Automatically closed issues count as resolved.",
            "Trackers outside GitHub are not visible.",
        ),
    ),
    IndicatorRule(
        id="contributors",
        label="Contributor activity",
        weight=10,
        summary="How many people do the work, and how evenly it is shared.",
        checks={
            "recent_authors": CheckRule(
                "Recent commit authors",
                35,
                "People with commits in the last 90 days. Five or more: full. Three: three "
                "quarters. Two: half. One: a quarter.",
            ),
            "concentration": CheckRule(
                "Shared ownership",
                35,
                "Share of commits by the most active contributor. Full at 50%, none at 95%.",
            ),
            "sustained": CheckRule(
                "Sustained participation",
                30,
                "Share of the last 12 full months with two or more active contributors. Months "
                "before the repository existed are left out. Needs at least 3.",
            ),
        },
        limitations=(
            "Commit counts do not measure the size or value of a contribution.",
            "Reviews, triage, design and support are not counted.",
            "A solo project scores low here by design. That is a continuity risk, not a fault.",
            "Commits whose email matches no GitHub account may be missing or counted separately.",
        ),
    ),
    IndicatorRule(
        id="licence",
        label="Licence",
        weight=10,
        summary="Whether others can tell how they may use the code.",
        checks={
            "licence_file": CheckRule("Licence file", 60, "A licence file is present."),
            "licence_recognised": CheckRule(
                "Recognised licence", 25, "GitHub matches the file to a known licence."
            ),
            "licence_in_readme": CheckRule(
                "Licence in README", 15, "The README mentions the licence."
            ),
        },
        limitations=(
            "This is not legal advice, and no judgement is made about which licence is suitable.",
            "Dependency licences and per-file licences are not inspected.",
        ),
    ),
    IndicatorRule(
        id="security",
        label="Security practices",
        weight=10,
        summary="Whether problems can be reported privately and risky code is caught early.",
        checks={
            "security": CheckRule(
                "Security policy",
                40,
                "A SECURITY file exists, here or in the owner's shared .github repository.",
            ),
            "dependency_updates": CheckRule(
                "Dependency updates",
                40,
                "A Dependabot or Renovate configuration exists. Not scored without a dependency "
                "manifest.",
            ),
            "security_scanning": CheckRule(
                "Security scanning",
                20,
                "A workflow or settings file for a scanner such as CodeQL exists. Not scored if "
                "none is found, because scanning can be turned on without a file.",
            ),
        },
        limitations=(
            "Checks for good habits. It does not look for vulnerabilities, and a high score does "
            "not mean that the code is safe.",
            "Private vulnerability reporting and security alerts are not visible.",
            "Updates managed by other tools, or settings shared across an organisation, can be "
            "missed.",
        ),
    ),
    IndicatorRule(
        id="organisation",
        label="Repository organisation",
        weight=10,
        summary="Whether the repository has the structure that makes changes safe.",
        checks={
            "ci": CheckRule("Continuous integration", 25, "A CI configuration file exists."),
            "tests": CheckRule("Automated tests", 25, "Test files or a test directory exist."),
            "manifest": CheckRule(
                "Dependency manifest", 15, "A recognised package or build manifest exists."
            ),
            "code_style": CheckRule(
                "Shared code style",
                10,
                "A formatter, linter or editor configuration file exists. Not scored if the "
                "settings may be inside pyproject.toml, setup.cfg or package.json.",
            ),
            "gitignore": CheckRule("Ignore rules", 10, "A .gitignore file exists."),
            "change_history": CheckRule(
                "Change history", 10, "A changelog file or a GitHub release exists."
            ),
            "discoverability": CheckRule(
                "Description and topics", 5, "Half for a description, half for topics."
            ),
        },
        limitations=(
            "Checks that files exist, not that tests pass or cover the code.",
            "Recognises common file names, so an unusual layout can be missed.",
            "Some projects do not need every item, such as a manifest in a documentation project.",
        ),
    ),
    IndicatorRule(
        id="community",
        label="Community participation",
        weight=10,
        summary="Whether people outside the team are invited in and take part.",
        checks={
            "issue_templates": CheckRule("Issue templates", 20, "An issue template exists."),
            "pull_template": CheckRule(
                "Pull request template", 15, "A pull request template exists."
            ),
            "external_pulls": CheckRule(
                "Outside pull requests",
                25,
                "People outside the team among sampled pull request authors. Full at five.",
            ),
            "external_issues": CheckRule(
                "Outside issue reports",
                20,
                "People outside the team among sampled issue authors. Full at ten.",
            ),
            "reviewers": CheckRule(
                "Code review discussion",
                20,
                "People who left line comments on pull requests in the last 90 days. Two or "
                "more: full. One: half.",
            ),
        },
        limitations=(
            "Stars and forks are shown but not scored, because popularity is not health.",
            "Team members who hide their membership appear as outside contributors.",
            "Approvals and reviews without line comments are not counted.",
        ),
    ),
)

INDICATORS = {rule.id: rule for rule in _RULES}


def describe() -> Methodology:
    """The methodology as served by the API."""
    return Methodology(
        scoring=list(SCORING_RULES),
        indicators=[
            IndicatorMethod(
                id=rule.id,
                label=rule.label,
                weight=rule.weight,
                summary=rule.summary,
                checks=[
                    CheckMethod(label=c.label, max_points=c.max_points, rule=c.rule)
                    for c in rule.checks.values()
                ],
                limitations=list(rule.limitations),
            )
            for rule in _RULES
        ],
    )
