"""Turns exceptions into the API's error format."""

import logging
from datetime import UTC, datetime
from math import ceil

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.errors import GitHubRateLimited, RepoLensError
from app.schemas import ErrorBody, ErrorResponse

logger = logging.getLogger(__name__)


def _response(status: int, body: ErrorBody, headers: dict[str, str] | None = None) -> JSONResponse:
    content = ErrorResponse(error=body).model_dump(mode="json")
    return JSONResponse(content, status_code=status, headers=headers)


async def _known_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RepoLensError)
    retry_at = error.reset_at if isinstance(error, GitHubRateLimited) else None
    headers = None
    if retry_at is not None:
        seconds = (retry_at - datetime.now(UTC)).total_seconds()
        headers = {"Retry-After": str(max(1, ceil(seconds)))}
    body = ErrorBody(code=error.code, message=error.message, retry_at=retry_at)
    return _response(error.status_code, body, headers)


async def _invalid_request(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    problems = "; ".join(
        f"{'.'.join(str(part) for part in e['loc'])}: {e['msg']}" for e in error.errors()
    )
    return _response(422, ErrorBody(code="invalid_request", message=problems))


async def _unexpected_error(request: Request, error: Exception) -> JSONResponse:
    logger.error("Unhandled error for %s", request.url.path, exc_info=error)
    return _response(
        500,
        ErrorBody(code="internal_error", message="RepoLens ran into an unexpected problem."),
    )


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RepoLensError, _known_error)
    app.add_exception_handler(RequestValidationError, _invalid_request)
    app.add_exception_handler(Exception, _unexpected_error)
