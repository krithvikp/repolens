"""HTTP routes. They validate input and delegate to the service."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request

from app import __version__
from app.analysis.methodology import describe
from app.github.urls import make_ref, parse_repository_url
from app.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    ErrorResponse,
    HealthResponse,
    Methodology,
)
from app.services.analysis import AnalysisService

router = APIRouter(prefix="/api/v1")

ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "Missing or private repository."},
    422: {"model": ErrorResponse, "description": "Invalid repository address."},
    429: {"model": ErrorResponse, "description": "GitHub API rate limit reached."},
    451: {"model": ErrorResponse, "description": "Repository blocked by GitHub."},
    502: {"model": ErrorResponse, "description": "GitHub unavailable or credentials rejected."},
}


def get_service(request: Request) -> AnalysisService:
    service: AnalysisService = request.app.state.service
    return service


Service = Annotated[AnalysisService, Depends(get_service)]


@router.post("/analyses", response_model=AnalysisResponse, responses=ERRORS, tags=["analysis"])
async def analyse_url(body: AnalysisRequest, service: Service) -> AnalysisResponse:
    """Analyse the repository at a GitHub URL."""
    return await service.analyse(parse_repository_url(body.url), refresh=body.refresh)


@router.get(
    "/repositories/{owner}/{name}/analysis",
    response_model=AnalysisResponse,
    responses=ERRORS,
    tags=["analysis"],
)
async def analyse_repository(
    owner: str,
    name: str,
    service: Service,
    refresh: Annotated[bool, Query(description="Ask for new data.")] = False,
) -> AnalysisResponse:
    """Analyse a repository by owner and name."""
    return await service.analyse(make_ref(owner, name), refresh=refresh)


@router.get("/methodology", response_model=Methodology, tags=["about"])
async def methodology() -> Methodology:
    """How every score is calculated."""
    return describe()


@router.get("/health", response_model=HealthResponse, tags=["about"])
async def health(service: Service) -> HealthResponse:
    """Whether the server is up. Does not contact GitHub."""
    return HealthResponse(
        status="ok", version=__version__, github_authenticated=service.authenticated
    )
