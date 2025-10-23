from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from datetime import datetime
import logging

from src.middleware.exceptions import APIException

logger = logging.getLogger(__name__)


async def api_exception_handler(request: Request, exc: APIException) -> JSONResponse:
    """Handle custom API exceptions"""

    # Log the error with context
    logger.error(
        f"API Exception | "
        f"Path: {request.url.path} | "
        f"Method: {request.method} | "
        f"Error Code: {exc.error_code} | "
        f"Status: {exc.status_code} | "
        f"Detail: {exc.detail} | "
        f"Client: {request.client.host if request.client else 'Unknown'}"
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": get_error_name(exc.status_code),
            "error_code": exc.error_code,
            "detail": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "path": request.url.path,
            "extra": exc.extra
        }
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle FastAPI validation errors"""

    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"])
        errors.append({
            "field": field,
            "message": error["msg"],
            "type": error["type"]
        })

    # Log validation errors
    logger.warning(
        f"Validation Error | "
        f"Path: {request.url.path} | "
        f"Method: {request.method} | "
        f"Errors: {errors} | "
        f"Client: {request.client.host if request.client else 'Unknown'}"
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Unprocessable Entity",
            "error_code": "VALIDATION_ERROR",
            "detail": "Request validation failed",
            "status_code": 422,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "path": request.url.path,
            "extra": {"validation_errors": errors}
        }
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected exceptions"""

    # Log with full traceback
    logger.exception(
        f"Unexpected Error | "
        f"Path: {request.url.path} | "
        f"Method: {request.method} | "
        f"Error: {str(exc)} | "
        f"Client: {request.client.host if request.client else 'Unknown'}"
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "error_code": "INTERNAL_SERVER_ERROR",
            "detail": "An unexpected error occurred. Please try again later.",
            "status_code": 500,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "path": request.url.path,
            "extra": {}
        }
    )


def get_error_name(status_code: int) -> str:
    """Get human-readable error name from status code"""
    error_names = {
        400: "Bad Request",
        401: "Unauthorized",
        403: "Forbidden",
        404: "Not Found",
        422: "Unprocessable Entity",
        429: "Too Many Requests",
        500: "Internal Server Error",
        502: "Bad Gateway",
        503: "Service Unavailable",
        504: "Gateway Timeout"
    }
    return error_names.get(status_code, "Error")