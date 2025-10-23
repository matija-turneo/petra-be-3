from functools import lru_cache

from src.config import get_settings
from src.adapters.currency_adapter import CurrencyAdapter
from src.adapters.claude_adapter import ClaudeAdapter
from src.adapters.turneo_adapter import TurneoAdapter
from src.services.booking_service import BookingService


@lru_cache()
def get_turneo_adapter() -> TurneoAdapter:
    return TurneoAdapter(get_settings())


@lru_cache()
def get_currency_adapter() -> CurrencyAdapter:
    return CurrencyAdapter(get_settings())


@lru_cache()
def get_openai_adapter() -> ClaudeAdapter:
    return ClaudeAdapter(get_settings())

@lru_cache()
def get_booking_service() -> BookingService:
    return BookingService(get_turneo_adapter(), get_currency_adapter(), get_openai_adapter())