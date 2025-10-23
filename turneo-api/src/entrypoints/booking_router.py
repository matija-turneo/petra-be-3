from datetime import date

from fastapi import APIRouter, Query, Depends

from src.config import get_settings
from src.dependencies import get_booking_service
from src.entrypoints.models import (
    BookingsResponse,
    Currency,
    LLMQueryRequest,
    LLMQueryResponse
)
from src.services.booking_service import BookingService

settings = get_settings()

router = APIRouter(prefix="/bookings")


@router.get("", response_model=BookingsResponse)
async def get_bookings(
        date: date = Query(..., description="Booking date", example="2025-10-15"),
        currency: Currency = Query(..., description="Target currency code", example=Currency.USD),
        bookings_service: BookingService = Depends(get_booking_service),
) -> BookingsResponse:
    """
    Fetch booking data from Turneo API and convert prices to requested currency

    Args:
        date: Booking date
        currency: Target currency code from supported currencies

    Returns:
        List of bookings with converted prices and summary totals
    """
    return await bookings_service.get_bookings_with_conversion(date, currency)


@router.post("/summary", response_model=LLMQueryResponse)
async def get_booking_summary(
        request_data: LLMQueryRequest,
        bookings_service: BookingService = Depends(get_booking_service)
) -> LLMQueryResponse:
    """
    Use LLM to answer questions about booking data

    Args:
        request_data: Contains the user's query about bookings

    Returns:
        AI-generated answer to the query
    """
    return await bookings_service.get_ai_booking_summary(request_data.query)
