"""One HTTP translation boundary; never serialize exception text or inputs."""

import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.errors.codes import ErrorCode
from src.errors.exceptions import ApplicationError
from src.errors.schemas import ErrorDetail, ErrorResponse
from src.features.connections.errors import ConnectionErrorCode
from src.features.extractions.errors import EXTRACTION_STATUSES
from src.features.raw_datasets.errors import ASSEMBLY_STATUSES

logger = logging.getLogger(__name__)

APPLICATION_STATUSES: dict[str, int] = {
    code: 404 if code == ConnectionErrorCode.PROFILE_NOT_FOUND else 503
    for code in ConnectionErrorCode
}
APPLICATION_STATUSES.update(EXTRACTION_STATUSES)
APPLICATION_STATUSES.update(ASSEMBLY_STATUSES)


def error_response(
    status: int, code: str, headers: Mapping[str, str] | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=ErrorResponse(error=ErrorDetail(code=code)).model_dump(mode="json"),
        headers=headers,
    )


async def application_error_handler(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, ApplicationError) and exc.code in APPLICATION_STATUSES:
        return error_response(APPLICATION_STATUSES[exc.code], exc.code)
    return await internal_error_handler(request, exc)


async def validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return error_response(422, ErrorCode.INVALID_REQUEST)


async def http_error_handler(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, HTTPException):
        return await internal_error_handler(request, exc)
    code = {
        404: ErrorCode.NOT_FOUND,
        405: ErrorCode.METHOD_NOT_ALLOWED,
    }.get(exc.status_code, ErrorCode.HTTP_ERROR)
    return error_response(exc.status_code, code, exc.headers)


async def internal_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # Do not log exception text/tracebacks, bodies, URLs, or driver diagnostics.
    logger.error("Backend request failed: %s", ErrorCode.INTERNAL_ERROR)
    return error_response(500, ErrorCode.INTERNAL_ERROR)


class UnexpectedErrorMiddleware:
    """Catch errors before ServerErrorMiddleware can re-raise them to Uvicorn.

    Handling here also allows outer CORS middleware to decorate 500 responses.
    Once a response starts, HTTP cannot replace it: suppress sensitive exception
    diagnostics and leave the interrupted response for the server to close.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def tracked_send(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, tracked_send)
        except Exception as exc:
            response = await internal_error_handler(Request(scope), exc)
            if not started:
                await response(scope, receive, send)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApplicationError, application_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(HTTPException, http_error_handler)
    app.add_exception_handler(ResponseValidationError, internal_error_handler)
    app.add_middleware(UnexpectedErrorMiddleware)
