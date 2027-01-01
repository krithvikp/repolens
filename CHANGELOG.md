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
- Score history that shows which checks changed.
- Comparison of two repositories.
- Planner that projects the score from the fixes you choose.

### Changed

- Time before a repository existed no longer lowers its score.
- .NET and Xcode tests, and manifests in monorepos, are recognised.
- Code style is unknown, not missing, if its settings may be in a manifest.
- A general documentation heading earns half the points for API documentation, and "Built using" none for usage.
- Charts are downloaded only when needed.

### Fixed

- A specially written README could block the server for minutes.
- Visitors who made too many requests were told that the server had a problem.
