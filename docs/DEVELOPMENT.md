# Development

Set up the project [without Docker](INSTALLATION.md#without-docker) first.

## Layout

```text
backend/app/
  api/         HTTP routes and the error format
  services/    Saved reports, refreshing and shared requests
  github/      Address parsing, API client, collector and typed data
  analysis/    Indicators, scoring, methodology and recommendations
  db/          Table and report store
  schemas.py   Everything the API returns
frontend/src/
  api/         Client and types, mirroring schemas.py
  components/  Shared interface parts
  pages/       One file per page or report section
  hooks/ lib/  Data loading, routing, formatting
```

## Checks

| | Backend (`backend/`) | Frontend (`frontend/`) |
| --- | --- | --- |
| Tests | `pytest` | `npm test` |
| Lint | `ruff check .` | `npm run lint` |
| Format | `ruff format .` | `npm run format` |
| Types | `mypy` | `npm run typecheck` |

CI runs all of these, then builds the containers and checks that they answer.

Tests never use the network. `tests/fake_github.py` serves a healthy, invented repository, and each test changes only what it is about. To check against the real API, run `pytest -m live`. It uses your token if `REPOLENS_GITHUB_TOKEN` is set in the shell. Name other repositories in `LIVE_REPOSITORIES`, or start the "Live test" workflow from the Actions tab on GitHub.

To run the storage tests on PostgreSQL too, set `TEST_DATABASE_URL`.

## Add a check

1. Add a `CheckRule` to an indicator in `analysis/methodology.py`. The points must still total 100.
2. Record the result in that indicator's analyser. Use `graded`, `passed_if`, `unknown` or `not_applicable`. The builder raises an error if a documented check is missing.
3. Add its advice to `ADVICE` in `analysis/recommendations.py`.
4. Test the pass, fail and unknown cases.
5. Run `python -m scripts.write_methodology` and raise `REPORT_VERSION`.

The interface shows new checks without changes.

## Add data from GitHub

Add a type to `github/models.py` and a loader to `github/collector.py`, and raise `REQUESTS_PER_ANALYSIS`. Every request reduces how many analyses fit in the hourly limit, so it should earn its place.

## Interface

Colours are defined once, in `src/index.css`, for both themes. Keep text at a contrast of 4.5:1 or more, and never use colour alone to carry meaning.
