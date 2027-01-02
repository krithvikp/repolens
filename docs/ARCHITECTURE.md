# Architecture

## How an analysis runs

1. A route validates the address and calls `AnalysisService`.
2. The service returns a saved report if it is recent enough.
3. Otherwise `RepositoryCollector` makes about 15 requests to GitHub, plus up to three searches for busy repositories, and returns a `RepositorySnapshot`.
4. `build_report` turns the snapshot into a report.
5. The service saves the report, adds its score to the history and returns both.

## Decisions

**Missing data is part of the type.** Each part of a snapshot is a `Fetched` value: either data or the reason it is missing. Analysers cannot overlook a gap, and a failed request never looks like a zero. A file list that GitHub cut short makes absent files "unknown", not "missing".

**The engine is pure.** It has no network, clock or database. This makes every rule easy to test, and the same data always gives the same report.

**The methodology is data.** Weights, rules and limitations are defined in one file. Analysers must match it, the API serves it, the interface shows it and the documentation is generated from it. They cannot drift apart.

**Rate limiting stops the whole analysis.** Other failures leave a gap in the report. Running out of requests would leave many, so the analysis stops before it starts if too few remain. A saved report is then shown with a note.

**Samples are labelled.** RepoLens reads one page of 100 issues and pull requests, not the full history. Results that depend on unread pages are given as "at least" or left unscored. Charts cover only the time that a sample covers completely.

**Private means not found.** The token may be able to read private repositories, so the collector checks visibility before reading anything else.

**History explains itself.** Each record keeps the result of every check, so a change in score can be traced to its cause. Only records under the current `REPORT_VERSION` are shown, because a change to the rules is not a change to the project. Reports with temporary gaps are not recorded. While nothing changes, only the first and last of the equal records are kept.

**History travels with the report.** It has no address of its own, so it cannot outlive the check that a repository is still public.

**The planner repeats the scoring formula in the browser.** `lib/planner.ts` mirrors `analysis/scoring.py`, so a plan updates at once and costs no GitHub requests. Change both together.

**Reports are saved as JSON.** They are read and replaced whole, so separate tables would add work without benefit. `REPORT_VERSION` retires old ones when the format changes.

**Database work runs in threads.** Each analysis makes one short read and one write, which does not justify asynchronous database drivers.

**The interface has its own small router.** A handful of pages needs a few lines, not a library.

## Possible improvements

- Use GitHub's GraphQL API when a token is set. Reviews and exact counts would then take fewer requests.
- Offer a GitHub Action that comments when a score changes.
- Recognise README headings in other languages.
- Let projects mark checks that do not suit them, in a file in the repository.
- Add Alembic migrations before the history table has to change.
