# RepoLens

RepoLens examines a public GitHub repository and explains how healthy it is. It scores seven areas, shows the evidence behind every point, and lists what to improve first.

It uses fixed, [documented rules](docs/METHODOLOGY.md) and live data from the GitHub API. It makes no estimates: anything GitHub does not provide is shown as unknown and left out of the score.

> **Status: 0.1.0, an early release.** All automated checks pass, but it has not yet been used widely or run as a public service.

![A report: repository facts and a health score, with each indicator drawn as a strip of checks](docs/images/overview.png)

| Start page | Documentation | Recommendations |
| --- | --- | --- |
| ![Start page with a search box and a guide to reading reports](docs/images/landing.png) | ![Documentation report listing missing files and why they matter](docs/images/documentation.png) | ![Recommendations ordered by priority](docs/images/recommendations.png) |

| History | Comparison |
| --- | --- |
| ![A line chart of the overall score, above a list of the checks that changed it](docs/images/history.png) | ![Two repositories side by side, with where each does better](docs/images/compare.png) |

These are screenshots of the real interface. The `acme` repositories in them are invented test data.

## Features

- **Seven separate indicators:** documentation, maintenance, issues, contributors, licence, organisation and community.
- **Evidence for every check:** what was found, the points it earned and the limits of the conclusion.
- **Documentation report:** what is missing, why it matters and how to add it.
- **Contributor analytics:** who writes the code, commits per week, active contributors per month, and pull request and issue activity.
- **Maintenance report:** long-standing and unanswered issues, time to close, releases and review activity.
- **Score planner:** tick the recommendations you intend to follow and see what they would do to the score, worked out with the real rules. Copy the plan as a Markdown task list.
- **History with reasons:** not only how the score moved, but which checks moved it.
- **Comparison:** two repositories side by side, with the evidence for every difference.
- **Careful with limits:** saves reports, shares simultaneous requests and explains when GitHub's rate limit resets.
- **Accessible:** keyboard friendly, light and dark themes, and a table behind every chart.

## Quick start

With [Docker](https://docs.docker.com/get-docker/):

```bash
cp backend/.env.example .env    # then add a GitHub token (recommended)
docker compose up --build
```

Open <http://localhost:8080>.

Without Docker you need Python 3.12 or newer and Node.js 22.22.2, 24.15 or 26 (or a newer release of these). Start the API:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:create_app --factory --reload --env-file .env
```

Then, in a second terminal, start the interface:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. See [Installation](docs/INSTALLATION.md) for Windows, PostgreSQL and deployment.

## Configuration

Every setting is an environment variable, and all are optional. The one that matters is `REPOLENS_GITHUB_TOKEN`:

| | Requests per hour | New analyses per hour |
| --- | ---: | ---: |
| Without a token | 60 | about 4 |
| With a token | 5,000 | about 330 |

Use a [fine-grained token](https://github.com/settings/personal-access-tokens/new) with read-only access to public repositories and no other permissions. It stays on the server and is never sent to the browser. [Installation](docs/INSTALLATION.md#settings) lists the other settings.

## Usage

Paste a repository address such as `https://github.com/owner/repository`, or type `owner/repository`. Reports have stable addresses (`/r/owner/repository`) that you can share, and so do comparisons (`/compare/owner/repository/owner/repository`).

Or use the [API](docs/API.md):

```bash
curl http://localhost:8000/api/v1/repositories/octocat/Hello-World/analysis
```

## Technology

| Part | Built with |
| --- | --- |
| API | Python, FastAPI, Pydantic, SQLAlchemy, httpx |
| Interface | React, TypeScript, Vite, Tailwind CSS, Recharts |
| Storage | SQLite or PostgreSQL |
| Tooling | pytest, Vitest, Ruff, mypy, ESLint, Prettier, Docker, GitHub Actions |

## Architecture

```text
browser ─▶ API routes ─▶ analysis service ─▶ collector ─▶ GitHub REST API
                            │       │
                            │       └─▶ analysis engine (pure functions) ─▶ report
                            └─▶ report store (SQLite or PostgreSQL)
```

The collector turns GitHub's responses into typed data, in which every part is either a value or a reason why it is missing. The engine turns that into a report without touching the network, clock or database. [Architecture](docs/ARCHITECTURE.md) explains the decisions.

## Testing

```bash
cd backend && ruff check . && mypy && pytest
cd frontend && npm run lint && npm test && npm run build
```

`pytest -m live` also checks RepoLens against the real GitHub API. See [Development](docs/DEVELOPMENT.md).

## Known limitations

- Scores measure visible signs of good practice, not the quality of the code or its documentation. The thresholds are RepoLens's own judgement.
- Results are based on samples: the latest 100 pull requests, and the issues among the latest 100 and the oldest 100 open items. GitHub counts pull requests among those items.
- README sections are recognised from English headings.
- Documentation, trackers and releases outside GitHub are not seen.
- Approvals without line comments do not count as review activity, because reading them takes a request per pull request.
- GitHub calculates some statistics on demand. The first report on a repository may lack them for a few minutes.
- All visitors share one GitHub rate limit. The bundled nginx limits each visitor, but there are no accounts or quotas.
- There are no database migrations yet. Saved reports are only a cache, but the score history cannot be recreated if its table is dropped.
- History starts with the first analysis on your server, and only grows when someone asks for a report. It starts again when the scoring rules change.

## Contributing

Contributions are welcome, including reports of unfair scores. Start with [CONTRIBUTING.md](CONTRIBUTING.md). Please follow the [code of conduct](CODE_OF_CONDUCT.md), and report vulnerabilities [privately](SECURITY.md).

## Licence

[MIT](LICENSE). The bundled Fira Sans font is under the [SIL Open Font License](frontend/public/fonts/OFL.txt).

RepoLens is not affiliated with GitHub.
