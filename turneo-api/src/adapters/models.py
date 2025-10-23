from datetime import datetime, date

from pydantic import BaseModel, computed_field
from typing import List, Optional
from decimal import Decimal

from src.entrypoints.models import Currency


class SimpleRateQuantity(BaseModel):
    quantity: int


class SimplePrice(BaseModel):
    amount: Decimal
    currency: str


class SimpleExperience(BaseModel):
    name: str


class SimpleBooking(BaseModel):
    bookingCode: str
    rateName: str
    localTime: datetime
    time: str
    ratesQuantity: List[SimpleRateQuantity]
    finalPrice: SimplePrice
    experience: SimpleExperience

    @computed_field
    @property
    def total_participants(self) -> int:
        return sum(rq.quantity for rq in self.ratesQuantity)


class SimpleBookingsResponse(BaseModel):
    results: List[SimpleBooking]

    @computed_field
    @property
    def total_price(self) -> int:
        return sum(booking.finalPrice.amount for booking in self.results)


def parse_simple_bookings(response_json: dict) -> SimpleBookingsResponse:
    """
    Parse only the fields needed for the booking endpoint

    Args:
        response_json: Dictionary from response.json()

    Returns:
        SimpleBookingsResponse with simplified booking data
    """
    return SimpleBookingsResponse(**response_json)


class LLMQueryParams(BaseModel):
    date: Optional[str] = None
    currency: Optional[Currency] = None
    question: Optional[str] = None

def parse_LLM_query_params(value: str) -> LLMQueryParams:
    return LLMQueryParams.model_validate_json(value)
