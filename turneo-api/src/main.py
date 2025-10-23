import logging

import uvicorn
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from src.entrypoints.booking_router import router as booking_router
from src.config import get_settings
from src.middleware.exceptions import APIException
from src.middleware.error_handler import (
    api_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)
from src.middleware.logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

settings = get_settings()

app = FastAPI(
    title="Turneo Booking API",
    description="API for fetching and processing Turneo booking data",
    version="1.0.0"
)

app.add_exception_handler(APIException, api_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

app.include_router(booking_router)


@app.get("/ping")
async def ping() -> dict:
    """Ping endpoint to check if the API is alive"""
    logger.debug("Ping endpoint called")
    return {
        "message": "Hi, I am indeed alive. Thank you for checking up on me dear human."
    }


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
    )