# Security policy

## Supported versions

Fixes are made to the latest release and the `main` branch.

## Report a vulnerability

Please do not open a public issue. On the repository's **Security** tab, choose **Report a vulnerability**. Describe the problem, its effect and how to reproduce it. We will confirm the report, keep you informed and credit you if you wish.

> Maintainers: turn on private vulnerability reporting under Settings, Security, so that this button appears.

## How RepoLens protects data

- The GitHub token is read from the environment, is only sent to `api.github.com`, and is not logged or returned by the API.
- Private repositories are refused even if the token can read them, and look the same as missing ones.
- Only addresses on github.com are accepted. The server builds every request from a validated owner and name, so a visitor cannot make it contact another host.
- Errors returned to visitors contain no internal details.
- The bundled nginx sets a content security policy and limits requests per visitor.

## For people who run RepoLens

- Use a token with read-only access to public repositories and no other permissions.
- Serve it over HTTPS, through a reverse proxy or your host.
- Do not expose port 8000 directly. The request limit is in nginx. If another proxy sits in front of it, set its address in `frontend/nginx.conf` as the comments there explain, or all visitors will share one limit.
