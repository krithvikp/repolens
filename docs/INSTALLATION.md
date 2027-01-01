# Installation

## With Docker

You need Docker with Compose 2.20 or newer.

```bash
cp backend/.env.example .env    # then set REPOLENS_GITHUB_TOKEN
docker compose up --build
```

RepoLens is then at <http://localhost:8080>. Set `REPOLENS_PORT` in `.env` to use another port. Saved reports are kept in a Docker volume.

To use PostgreSQL instead of SQLite, add `POSTGRES_PASSWORD` to `.env` (letters and digits only, as it becomes part of an address) and run:

```bash
docker compose -f docker-compose.yml -f docker-compose.postgres.yml up --build
```

Compose passes the token and log level to the API. To change other settings, add them under `environment` in `docker-compose.yml`.

## Without Docker

You need Python 3.12 or newer and Node.js 22.22.2, 24.15 or 26 (or a newer release of these).

```bash
cd backend
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -e ".[dev]"         # add ,postgres for PostgreSQL
cp .env.example .env            # Windows: copy .env.example .env
uvicorn app.main:create_app --factory --reload --env-file .env
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The development server forwards `/api` to port 8000.

`npm install` creates `package-lock.json`. Commit it, so that everyone gets the same versions.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `REPOLENS_GITHUB_TOKEN` | none | Raises the GitHub limit from 60 to 5,000 requests an hour |
| `REPOLENS_DATABASE_URL` | `sqlite:///./repolens.db` | Any SQLAlchemy address. PostgreSQL: `postgresql+psycopg://user:password@host/name` |
| `REPOLENS_CACHE_TTL_MINUTES` | 360 | How long a report is reused |
| `REPOLENS_PARTIAL_CACHE_TTL_MINUTES` | 10 | The same, for reports with temporary gaps |
| `REPOLENS_MIN_REFRESH_MINUTES` | 5 | Newer reports are not replaced by "Analyse again" |
| `REPOLENS_GITHUB_TIMEOUT_SECONDS` | 20 | Time limit for each GitHub request |
| `REPOLENS_GITHUB_CONCURRENCY` | 4 | Simultaneous GitHub requests, 1 to 10 |
| `REPOLENS_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` |

An invalid value stops the server at startup with an explanation.

### Create a GitHub token

1. Open [New fine-grained personal access token](https://github.com/settings/personal-access-tokens/new).
2. Under repository access, choose read-only access to public repositories.
3. Add no other permissions, and set an expiry date.
4. Put the token in `.env`. Git ignores that file.

## Deployment

Any host that runs Docker Compose will do:

1. Copy the repository to the server and create `.env` with a token.
2. Run `docker compose up --build --detach`.
3. Put an HTTPS proxy, such as Caddy or your host's load balancer, in front of port 8080. Then uncomment the `set_real_ip_from` and `real_ip_header` lines in `frontend/nginx.conf`, fill in the proxy's address and rebuild. Otherwise all visitors share one request limit. Make sure visitors can only reach port 8080 through the proxy.
4. Read the notes for operators in [SECURITY.md](../SECURITY.md).
5. Check that `/api/v1/health` answers with `"github_authenticated": true`.

To host the parts separately, serve `frontend/dist` as static files, send unknown paths to `index.html`, and forward `/api` to the backend. Both must share one origin, because the API sets no CORS headers.

Run one backend process unless you need more. Each process shares simultaneous requests only within itself, so several may analyse the same repository twice. Nothing else depends on it.

To update, pull the new version and run step 2 again.

## Problems

| Symptom | Cause |
| --- | --- |
| "GitHub's request limit has been reached" | No token is set, or its allowance is used up. The page says when it resets. |
| "GitHub rejected this server's credentials" | The token is wrong, revoked or expired. |
| Statistics "still calculating" | GitHub prepares them on first request. Analyse again in a few minutes. |
| "No connection to the server" | The backend is not running on port 8000. |
