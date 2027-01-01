"""Application factory. Run with ``uvicorn app.main:create_app --factory``."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app import __version__
from app.api.errors import install_error_handlers
from app.api.routes import router
from app.config import Settings
from app.db.store import ReportStore, SqlReportStore
from app.github.client import GitHubClient, build_http_client
from app.github.collector import RepositoryCollector
from app.services.analysis import AnalysisService

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    http: httpx.AsyncClient | None = None,
    store: ReportStore | None = None,
) -> FastAPI:
    """Build the application. Tests pass their own HTTP client and store."""
    config = settings or Settings.from_env()
    logging.basicConfig(
        level=config.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    # httpx logs every request at INFO, which drowns out the application's own logs.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        client = http or build_http_client(config)
        reports = store or SqlReportStore(config.database_url)
        if config.github_token is None:
            logger.warning(
                "No REPOLENS_GITHUB_TOKEN is set. GitHub allows 60 requests an hour, which is "
                "about four analyses."
            )
        github = GitHubClient(client, concurrency=config.github_concurrency)
        app.state.service = AnalysisService(RepositoryCollector(github), reports, config)
        try:
            yield
        finally:
            await client.aclose()
            reports.close()

    app = FastAPI(
        title="RepoLens API",
        version=__version__,
        description="Health analysis for public GitHub repositories.",
        lifespan=lifespan,
    )
    app.include_router(router)
    install_error_handlers(app)
    return app
