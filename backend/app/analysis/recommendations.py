"""Practical advice for every check that did not pass."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.schemas import Indicator, Priority, Recommendation

GITHUB_DOCS = "https://docs.github.com/en"
COMMUNITY_DOCS = f"{GITHUB_DOCS}/communities/setting-up-your-project-for-healthy-contributions"


@dataclass(frozen=True)
class Advice:
    title: str
    why: str
    steps: tuple[str, ...]
    url: str | None = None


ADVICE = {
    "readme": Advice(
        "Add a README",
        "It is the first thing visitors see. Without one they cannot tell what the project does.",
        (
            "Create README.md in the root directory.",
            "Open with what the project does and who it is for.",
            "Then cover installation, a short usage example and the licence.",
        ),
        f"{GITHUB_DOCS}/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes",
    ),
    "readme_depth": Advice(
        "Expand the README",
        "A very short README leaves people to read the source before they can judge the project.",
        (
            "Explain the problem the project solves and when to use something else.",
            "State the supported platforms and versions.",
            "Link to longer documentation if it lives elsewhere.",
        ),
    ),
    "installation": Advice(
        "Document how to install the project",
        "People who cannot get the project running in a few minutes usually leave.",
        (
            "Add an “Installation” section to the README.",
            "List the prerequisites with version numbers.",
            "Give commands that can be copied, and test them on a clean machine.",
        ),
    ),
    "usage": Advice(
        "Show a working example",
        "An example shows what the project does faster than a description can.",
        (
            "Add a “Usage” section with the smallest example that does something useful.",
            "Show the expected output.",
            "Put longer examples in an examples directory and run them in CI.",
        ),
    ),
    "api_docs": Advice(
        "Document the API",
        "Without a reference, users depend on reading the source and may rely on internals.",
        (
            "List the public functions, commands or endpoints with their parameters and errors.",
            "Generate the reference from source comments or an OpenAPI file where possible.",
            "Link to it from the README.",
        ),
    ),
    "contributing": Advice(
        "Introduce a contribution guide",
        "It answers the questions every new contributor has, and saves reviewers repeating them.",
        (
            "Create CONTRIBUTING.md.",
            "Explain how to set up the project, run the tests and propose a change.",
            "Say what kinds of contribution you want and how long a review usually takes.",
        ),
        f"{COMMUNITY_DOCS}/setting-guidelines-for-repository-contributors",
    ),
    "code_of_conduct": Advice(
        "Adopt a code of conduct",
        "It tells people what behaviour to expect and where to report a problem.",
        (
            "Add CODE_OF_CONDUCT.md. The Contributor Covenant is a common starting point.",
            "Name a contact who will act on reports.",
        ),
        f"{COMMUNITY_DOCS}/adding-a-code-of-conduct-to-your-project",
    ),
    "security": Advice(
        "Publish a security policy",
        "Without a private contact, a vulnerability may be reported in a public issue.",
        (
            "Add SECURITY.md with a private way to report vulnerabilities.",
            "State which versions receive fixes.",
            "Consider turning on GitHub's private vulnerability reporting.",
        ),
        f"{GITHUB_DOCS}/code-security/getting-started/adding-a-security-policy-to-your-repository",
    ),
    "dependency_updates": Advice(
        "Automate dependency updates",
        "Outdated dependencies are a common way for known vulnerabilities to get in.",
        (
            "Add .github/dependabot.yml with an entry for each package manager.",
            "Group minor updates, so that they arrive as a few pull requests.",
            "Let CI test each update before you merge it.",
        ),
        f"{GITHUB_DOCS}/code-security/dependabot/dependabot-version-updates/configuring-dependabot-version-updates",
    ),
    "security_scanning": Advice(
        "Scan the code for security problems",
        "A scanner catches common mistakes before they are released.",
        ("Turn on code scanning in the repository's security settings.",),
        f"{GITHUB_DOCS}/code-security/code-scanning/enabling-code-scanning/configuring-default-setup-for-code-scanning",
    ),
    "last_commit": Advice(
        "Say whether the project is still maintained",
        "With no recent commits, users cannot tell a finished project from a neglected one.",
        (
            "If the project is stable, say so near the top of the README.",
            "If it needs help, ask for maintainers.",
            "If it is finished with, archive it and suggest an alternative.",
        ),
    ),
    "commit_rhythm": Advice(
        "Spread maintenance over the year",
        "Long quiet periods leave dependency updates and small fixes to pile up.",
        (
            "Automate dependency updates, for example with Dependabot.",
            "Set aside a regular time for triage and small fixes.",
        ),
    ),
    "pull_resolution": Advice(
        "Resolve waiting pull requests",
        "Contributors whose work gets no decision seldom contribute again.",
        (
            "Review the oldest open pull requests, and merge or close each with a reason.",
            "Ask active contributors to help with reviews.",
            "Say in CONTRIBUTING.md how long reviews usually take.",
        ),
    ),
    "release": Advice(
        "Publish a new release",
        "Users who install releases do not get the fixes on the default branch.",
        (
            "Release the changes made since the last tag.",
            "Automate releases so that publishing one is cheap.",
        ),
        f"{GITHUB_DOCS}/repositories/releasing-projects-on-github/about-releases",
    ),
    "not_archived": Advice(
        "Point users to an alternative",
        "An archived repository accepts no fixes, including security fixes.",
        ("Add a note to the README naming a maintained replacement, if there is one.",),
    ),
    "resolution": Advice(
        "Work through open issues",
        "A backlog that only grows hides the important reports.",
        (
            "Close issues that are duplicates, resolved or out of scope, with a short reason.",
            "Label the rest by type and priority.",
            "Mark approachable ones “good first issue” to invite help.",
        ),
    ),
    "response": Advice(
        "Reply to unanswered issues",
        "A first reply, even a short one, shows that reports are read.",
        (
            "Start with the unanswered issues listed on the maintenance page.",
            "Use saved replies for common requests.",
            "Share triage between several people.",
        ),
    ),
    "long_standing": Advice(
        "Review long-standing issues",
        "Old, silent issues make it hard to see what is still true.",
        (
            "Ask whether each still happens on the latest version.",
            "Close those that no longer apply, and say that they can be reopened.",
            "Prefer a manual review to a bot that closes issues on a timer.",
        ),
    ),
    "recent_authors": Advice(
        "Invite more contributors",
        "With few active authors, progress depends on their free time.",
        (
            "Label small, well-described tasks “good first issue”.",
            "Say in the README that help is welcome, and with what.",
        ),
    ),
    "concentration": Advice(
        "Share ownership of the code",
        "When one person writes most of the code, the project stops if they do.",
        (
            "Give a second person release and merge rights.",
            "Write down how to release and how the main parts fit together.",
            "Leave some tasks for others, and review rather than write them.",
        ),
    ),
    "sustained": Advice(
        "Encourage repeat contributions",
        "People who come back become the reviewers and maintainers of the future.",
        (
            "Review first contributions quickly, and thank the author.",
            "Offer regular contributors a next task or more responsibility.",
        ),
    ),
    "licence_file": Advice(
        "Add a licence",
        "Without a licence, others generally have no permission to use, change or share the code.",
        (
            "Choose a licence. choosealicense.com compares the common ones.",
            "Add its full text as LICENSE in the root directory.",
            "If others hold copyright in the code, get their agreement first.",
        ),
        "https://choosealicense.com",
    ),
    "licence_recognised": Advice(
        "Clarify the licence",
        "Tools and companies check licences automatically, and skip what they cannot recognise.",
        (
            "Use the unmodified text of a standard licence in LICENSE.",
            "Move extra terms or notices to a separate file.",
        ),
        f"{GITHUB_DOCS}/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository",
    ),
    "licence_in_readme": Advice(
        "Mention the licence in the README",
        "Readers can then see at once how they may use the project.",
        ("Add a short “Licence” section to the README that names and links to the licence.",),
    ),
    "ci": Advice(
        "Run checks automatically",
        "CI shows whether a change works before anyone reviews it.",
        (
            "Add a workflow in .github/workflows that builds the project and runs its tests.",
            "Run it on every pull request.",
            "Require it to pass before merging.",
        ),
        f"{GITHUB_DOCS}/actions/get-started/quickstart",
    ),
    "tests": Advice(
        "Add automated tests",
        "Tests let contributors change code without fear of breaking it unnoticed.",
        (
            "Start with the behaviour users depend on most.",
            "Add a test with every bug fix.",
            "Document the command that runs them.",
        ),
    ),
    "manifest": Advice(
        "Declare dependencies in a manifest",
        "A standard manifest lets tools install, build and update the project.",
        ("Add the standard manifest for the language, such as pyproject.toml or package.json.",),
    ),
    "code_style": Advice(
        "Share code style settings",
        "An automatic formatter ends style debates in review.",
        (
            "Add a formatter or linter configuration, or at least an .editorconfig.",
            "Check it in CI.",
        ),
    ),
    "gitignore": Advice(
        "Add a .gitignore file",
        "It keeps build output and local secrets from being committed by accident.",
        ("Start from the template for your language at github.com/github/gitignore.",),
        "https://github.com/github/gitignore",
    ),
    "change_history": Advice(
        "Keep a changelog",
        "Users need to know what changed before they upgrade.",
        (
            "Add CHANGELOG.md, or write notes for each GitHub release.",
            "Call out breaking changes clearly.",
        ),
        "https://keepachangelog.com",
    ),
    "discoverability": Advice(
        "Complete the description and topics",
        "They help people find the project through GitHub search.",
        ("Open the gear menu beside “About” on the repository page and fill in both.",),
    ),
    "issue_templates": Advice(
        "Add issue templates",
        "A template asks for the version and steps to reproduce before you have to.",
        (
            "Add a bug report and a feature request form in .github/ISSUE_TEMPLATE.",
            "Keep each short, and only require what you always need.",
        ),
        f"{GITHUB_DOCS}/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository",
    ),
    "pull_template": Advice(
        "Add a pull request template",
        "It reminds authors to explain the change and how they tested it.",
        ("Add .github/PULL_REQUEST_TEMPLATE.md with a summary and a short checklist.",),
        f"{GITHUB_DOCS}/communities/using-templates-to-encourage-useful-issues-and-pull-requests/creating-a-pull-request-template-for-your-repository",
    ),
    "external_pulls": Advice(
        "Make outside contributions easier",
        "Few pull requests come from outside the team, so most fixes depend on its members.",
        (
            "Keep a short list of tasks that need no inside knowledge.",
            "Check that a newcomer can build and test the project from the documentation alone.",
        ),
    ),
    "external_issues": Advice(
        "Invite feedback from users",
        "Reports from outside the team show how the project behaves in real use.",
        ("Say in the README where to ask questions and report problems.",),
    ),
    "reviewers": Advice(
        "Review changes in the open",
        "Review comments teach contributors, and record why decisions were made.",
        (
            "Ask for a second person's review on significant changes.",
            "Comment on the lines concerned, so that the discussion stays with the code.",
        ),
    ),
}

# Still useful when a repository is read-only.
_USEFUL_WHEN_ARCHIVED = frozenset({"not_archived"})

# Advice that is pointless until another check passes, such as clarifying a missing licence.
_COVERED_BY = {
    "readme_depth": "readme",
    "licence_recognised": "licence_file",
    "licence_in_readme": "licence_file",
}


def _priority(lost: float) -> Priority:
    """Rank by the points a fix could add to the overall score (0 to 100 scale)."""
    return "high" if lost >= 2.5 else "medium" if lost >= 1.2 else "low"


def recommend(indicators: Sequence[Indicator], *, archived: bool) -> list[Recommendation]:
    """Advice for failed and partly met checks, most valuable first.

    Unknown checks never produce advice: a gap in the data is not a gap in the project.
    """
    total_weight = sum(i.weight for i in indicators)
    failed = {c.id for i in indicators for c in i.checks if c.status == "fail"}
    ranked: list[tuple[float, Recommendation]] = []
    for indicator in indicators:
        for check in indicator.checks:
            if check.points is None or check.points >= check.max_points:
                continue
            if archived and check.id not in _USEFUL_WHEN_ARCHIVED:
                continue
            if _COVERED_BY.get(check.id) in failed:
                continue
            advice = ADVICE[check.id]
            lost = (check.max_points - check.points) * indicator.weight / total_weight
            ranked.append(
                (
                    lost,
                    Recommendation(
                        id=check.id,
                        indicator=indicator.id,
                        title=advice.title,
                        priority=_priority(lost),
                        missing=check.detail,
                        why_it_matters=advice.why,
                        steps=list(advice.steps),
                        learn_more_url=advice.url,
                    ),
                )
            )
    ranked.sort(key=lambda pair: -pair[0])
    return [recommendation for _, recommendation in ranked]
