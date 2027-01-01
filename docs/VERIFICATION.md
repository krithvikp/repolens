# Verification of 0.1.0

The first version was written where packages could not be installed and the GitHub API and Docker could not be reached. Temporary stand-ins, which are not in this repository, replaced the missing libraries. This page records the difference. Delete it once CI passes.

## Run

| What | Result |
| --- | --- |
| Backend tests, with invented GitHub data | 175 passed. Used the real httpx and Pydantic, and a stand-in for FastAPI. |
| Frontend tests, in Chromium | 42 passed. Used the real React, and stand-ins for Vitest, Testing Library and Recharts. |
| Ruff lint and format | Passed |
| mypy, strict | No errors except those caused by FastAPI and SQLAlchemy being absent |
| TypeScript, strict | Passed with simplified types for React and Recharts |
| Every page in Chromium | No script errors or sideways scrolling at 1280 and 375 pixels. Text contrast at least 4.5:1 in both themes. |
| Compose files | Accepted by `docker compose config` |

## Not run

| What | How to check |
| --- | --- |
| The storage tests (SQLAlchemy, SQLite and PostgreSQL) | `pytest tests/test_store.py` |
| The API on FastAPI itself | `pytest` |
| A real repository through the GitHub API | `pytest -m live` |
| Charts drawn by Recharts | `npm run dev`, then open a report's Contributors page |
| `npm install`, ESLint, Vitest and the Vite build | The `npm` commands in [Development](DEVELOPMENT.md) |
| Container builds and the nginx configuration | `docker compose up --build` |
| The CI workflow | Push to GitHub |
