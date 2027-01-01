# API

The base path is `/api/v1`. No sign-in is needed. A running server has interactive documentation at `/docs` and an OpenAPI file at `/openapi.json` (port 8000).

## Analyse by address

`POST /analyses`

```json
{ "url": "https://github.com/owner/repository", "refresh": false }
```

Accepts web addresses, SSH addresses and `owner/repository`.

## Analyse by name

`GET /repositories/{owner}/{name}/analysis?refresh=false`

Both return the same:

| Field | Meaning |
| --- | --- |
| `report` | The report described below |
| `history` | Recorded scores, oldest first. Each has `generated_at`, `score` and `changes`: the checks whose points changed, with `before`, `after` and `detail`. |
| `cached` | `true` if it was saved earlier |
| `stale_reason` | Set if new data could not be loaded and an old report is returned |

`refresh` asks for new data. It is ignored if the report is less than five minutes old.

### The report

| Field | Meaning |
| --- | --- |
| `repository` | Facts from GitHub. `null` means unknown. |
| `overall` | Weighted score, and how many indicators it includes |
| `indicators` | Seven indicators, each with `score`, `coverage`, `checks` and `limitations` |
| `documentation` | Each documentation item, with evidence and a suggestion |
| `contributors` | Distribution and activity over time |
| `maintenance` | Issue findings, releases, reviews and observations |
| `recommendations` | Ordered advice: `missing`, `why_it_matters`, `steps` |
| `data_gaps` | What could not be determined, why, and whether that is `temporary` |
| `rate_limit` | GitHub allowance when the analysis began |

A check's `status` is `pass`, `partial`, `fail`, `unknown` or `not_applicable`. The last two have no points and do not affect the score.

## Methodology

`GET /methodology` returns the scoring rules as data.

## Health

`GET /health` shows that the server is up and whether it has a GitHub token. It does not contact GitHub.

## Errors

```json
{
  "error": {
    "code": "github_rate_limited",
    "message": "The GitHub API rate limit for this RepoLens server has been reached. …",
    "retry_at": "2026-06-15T13:00:00Z"
  }
}
```

| Status | Code | Meaning |
| ---: | --- | --- |
| 404 | `repository_not_found` | Missing or private. The two are not told apart. |
| 422 | `invalid_repository_url` | Not a GitHub repository address |
| 422 | `invalid_request` | The request itself is malformed |
| 429 | `github_rate_limited` | Wait until `retry_at`. Also sent as a `Retry-After` header when known. |
| 451 | `repository_blocked` | Blocked by GitHub |
| 502 | `github_unavailable` | GitHub did not answer properly |
| 502 | `github_authentication_failed` | The server's token was rejected |
| 500 | `internal_error` | A fault in RepoLens. Details are in the server log. |

Behind the bundled nginx, each address may make 30 requests a minute. Beyond that it answers 429 with the code `too_many_requests`.
