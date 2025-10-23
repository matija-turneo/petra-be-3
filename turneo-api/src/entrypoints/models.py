from pydantic import BaseModel
from datetime import datetime, date
from typing import List
from enum import Enum


class Currency(str, Enum):
    """Supported currency codes"""
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"
    AUD = "AUD"


class BookingItem(BaseModel):
    """Individual booking item"""
    booking_code: str
    experience_name: str
    rate_name: str
    booking_datetime: datetime
    participants: int
    total_price_original: float
    original_currency: str
    total_price_requested: float
    requested_currency: str


class BookingSummary(BaseModel):
    """Summary of all bookings"""
    total_original: float
    original_currency: str
    total_requested: float
    requested_currency: str
    number_of_bookings: int


class BookingsResponse(BaseModel):
    """Complete response for bookings endpoint"""
    bookings: List[BookingItem]
    summary: BookingSummary


class LLMQueryRequest(BaseModel):
    """Request model for LLM summary endpoint"""
    query: str

    class Config:
        json_schema_extra = {
            "example": {
                "query": "What was the total value of bookings on 2024-01-15 in USD?"
            }
        }


class LLMQueryResponse(BaseModel):
    """Response model for LLM summary endpoint"""
    answer: str


class ErrorResponse(BaseModel):
    """Standardized error response"""
    error: str
    error_code: str
    detail: str
    status_code: int
    timestamp: str
    path: str
    extra: dict = {}
