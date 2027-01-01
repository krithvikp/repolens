# Contributing to RepoLens

Thank you for helping. Bug reports, scoring feedback, documentation and code are all useful.

## Report a problem or suggest a change

Open an issue with the matching template. For an unfair score, include a public repository that shows it. Report vulnerabilities [privately](SECURITY.md), never in an issue.

For anything larger than a small fix, open an issue first so that we can agree on the approach.

## Make a change

1. Fork the repository and create a branch.
2. Set up the project as described in [Development](docs/DEVELOPMENT.md).
3. Make the change, with tests.
4. Run the checks:

   ```bash
   cd backend && ruff check . && ruff format . && mypy && pytest
   cd frontend && npm run lint && npm run format && npm test && npm run build
   ```

5. Open a pull request that explains what changed and why.

## Principles

- **Never invent data.** If GitHub does not provide something, report it as unknown.
- **Show the evidence.** Each check says what it observed.
- **No verdicts.** Describe signals and their limits. Do not call a project abandoned.
- **Public data only.** Nothing may read a private repository, even if a token could.
- **Few dependencies.** Explain in the pull request why a new one is needed.

## Change the scoring

Weights and rules live in `backend/app/analysis/methodology.py`. When you change them:

1. Change the analyser and its tests to match.
2. Run `python -m scripts.write_methodology` in `backend` to update the documentation.
3. Raise `REPORT_VERSION` in `backend/app/schemas.py`, so that old saved reports are not reused.
4. Explain in the pull request which projects gain or lose, and why that is fairer.

By contributing you agree that your work is released under the [MIT licence](LICENSE).
