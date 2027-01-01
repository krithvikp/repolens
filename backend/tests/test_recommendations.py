from tests.fake_github import BASE


def test_each_recommendation_is_complete(github, analyse) -> None:
    github.set_tree([])
    github.fail(f"{BASE}/readme", 404)
    github.routes[BASE].update(license=None, description=None, topics=[])
    recommendations = analyse().recommendations
    assert {
        "installation",
        "contributing",
        "licence_file",
        "issue_templates",
        "api_docs",
        "tests",
    } <= {r.id for r in recommendations}
    for item in recommendations:
        assert item.missing
        assert item.why_it_matters
        assert item.steps
        assert item.learn_more_url is None or item.learn_more_url.startswith("https://")


def test_ordered_by_priority(github, analyse) -> None:
    github.set_tree([])
    order = {"high": 0, "medium": 1, "low": 2}
    ranks = [order[r.priority] for r in analyse().recommendations]
    assert ranks == sorted(ranks)


def test_only_what_is_missing(github, analyse) -> None:
    before = {r.id for r in analyse().recommendations}
    tree = github.routes[f"{BASE}/git/trees/HEAD"]["tree"]
    tree[:] = [f for f in tree if f["path"] != "CONTRIBUTING.md"]
    assert {r.id for r in analyse().recommendations} - before == {"contributing"}


def test_missing_data_gives_no_advice(github, analyse) -> None:
    github.fail(f"{BASE}/git/trees/HEAD", 500)
    assert not {"ci", "tests", "contributing"} & {r.id for r in analyse().recommendations}


def test_no_advice_about_details_of_something_missing(github, analyse) -> None:
    github.set_tree([])
    github.fail(f"{BASE}/readme", 404)
    github.routes[BASE]["license"] = None
    advised = {r.id for r in analyse().recommendations}
    assert {"readme", "licence_file"} <= advised
    assert not {"readme_depth", "licence_recognised", "licence_in_readme"} & advised
