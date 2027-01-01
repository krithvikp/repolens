# Changelog

This project follows [semantic versioning](https://semver.org). The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased: 0.1.0

### Added

- Analysis of public GitHub repositories with seven documented indicators.
- Documentation, contributor, maintenance and recommendation reports.
- HTTP API with a published methodology.
- Saved reports in SQLite or PostgreSQL.
- Web interface in light and dark themes.
- Docker Compose setup and CI workflow.

### Fixed

- A specially written README could block the server for minutes.
- Visitors who made too many requests were told that the server had a problem.
