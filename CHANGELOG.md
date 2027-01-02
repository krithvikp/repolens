# Changelog

This project follows [semantic versioning](https://semver.org). The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased: 0.1.0

### Added

- Analysis of public GitHub repositories with eight documented indicators.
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

- Busy repositories are judged on issues and pull requests that are old enough, instead of getting no score because their latest 100 are only days old.
- Long-standing issues are counted exactly when there are more than 100 old open issues.
- Top-level files such as LICENSE are found in repositories with too many files to list.
- A security policy shared from the owner's `.github` repository counts.
- AI coding agents and other automation that GitHub lists as users no longer count as contributors.
- A `doc` directory of source code no longer counts as documentation, and guides in `docs` count as usage examples.
- A specially written README could block the server for minutes.
- Visitors who made too many requests were told that the server had a problem.
