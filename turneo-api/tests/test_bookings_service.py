import pytest
from datetime import date, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, Mock

from src.services.booking_service import BookingService
from src.entrypoints.models import Currency, BookingsResponse
from src.adapters.models import (
    SimpleBooking, SimpleBookingsResponse, SimplePrice,
    SimpleExperience, SimpleRateQuantity
)
from src.middleware.exceptions import ResourceNotFoundException, LLMException


@pytest.fixture
def mock_turneo_adapter():
    """Mock Turneo API adapter"""
    return AsyncMock()


@pytest.fixture
def mock_currency_adapter():
    """Mock Currency API adapter"""
    mock = AsyncMock()
    mock.convert_amount = Mock(side_effect=lambda amt, rate: round(amt * rate, 2))
    return mock


@pytest.fixture
def mock_claude_adapter():
    """Mock Claude API adapter"""
    return AsyncMock()


@pytest.fixture
def booking_service(mock_turneo_adapter, mock_currency_adapter, mock_claude_adapter):
    """Create booking service with mocked dependencies"""
    return BookingService(
        turneo_adapter=mock_turneo_adapter,
        currency_adapter=mock_currency_adapter,
        claude_adapter=mock_claude_adapter
    )


@pytest.fixture
def sample_bookings():
    """Sample booking data from Turneo API"""
    return SimpleBookingsResponse(
        results=[
            SimpleBooking(
                bookingCode="BK001",
                rateName="Standard Rate",
                localTime=datetime(2024, 1, 15, 10, 0, 0),
                time="10:00",
                ratesQuantity=[SimpleRateQuantity(quantity=2)],
                finalPrice=SimplePrice(amount=Decimal("100.00"), currency="EUR"),
                experience=SimpleExperience(name="City Walking Tour")
            ),
            SimpleBooking(
                bookingCode="BK002",
                rateName="Premium Rate",
                localTime=datetime(2024, 1, 15, 14, 0, 0),
                time="14:00",
                ratesQuantity=[SimpleRateQuantity(quantity=3)],
                finalPrice=SimplePrice(amount=Decimal("150.00"), currency="EUR"),
                experience=SimpleExperience(name="Museum Visit")
            )
        ]
    )


# ==================== HAPPY PATH TESTS ====================

@pytest.mark.asyncio
async def test_get_bookings_same_currency(
        booking_service,
        mock_turneo_adapter,
        mock_currency_adapter,
        sample_bookings
):
    """Test fetching bookings when no currency conversion needed"""
    # Arrange
    mock_turneo_adapter.get_bookings.return_value = sample_bookings
    mock_currency_adapter.get_exchange_rate.return_value = 1.0
    mock_currency_adapter.convert_amount.side_effect = lambda amt, rate: round(amt * rate, 2)

    # Act
    result = await booking_service.get_bookings_with_conversion(
        date(2024, 1, 15),
        Currency.EUR
    )

    # Assert
    assert isinstance(result, BookingsResponse)
    assert len(result.bookings) == 2
    assert result.bookings[0].booking_code == "BK001"
    assert result.bookings[0].total_price_original == 100.00
    assert result.bookings[0].original_currency == "EUR"
    assert result.summary.total_original == 250.00
    assert result.summary.number_of_bookings == 2

    # Verify Turneo API was called
    mock_turneo_adapter.get_bookings.assert_called_once_with("2024-01-15", "2024-01-16")


@pytest.mark.asyncio
async def test_get_bookings_with_currency_conversion(
        booking_service,
        mock_turneo_adapter,
        mock_currency_adapter,
        sample_bookings
):
    """Test fetching bookings with currency conversion"""
    # Arrange
    mock_turneo_adapter.get_bookings.return_value = sample_bookings
    mock_currency_adapter.get_exchange_rate.return_value = 1.12  # EUR to USD
    mock_currency_adapter.convert_amount.side_effect = lambda amt, rate: round(amt * rate, 2)

    # Act
    result = await booking_service.get_bookings_with_conversion(
        date(2024, 1, 15),
        Currency.USD
    )

    # Assert
    assert result.bookings[0].total_price_requested == 112.00  # 100 * 1.12
    assert result.bookings[0].requested_currency == "USD"
    assert result.summary.total_requested == 280.00  # 250 * 1.12

    # Verify exchange rate was fetched
    mock_currency_adapter.get_exchange_rate.assert_called_once_with("EUR", Currency.USD)


@pytest.mark.asyncio
async def test_get_bookings_calculates_participants(
        booking_service,
        mock_turneo_adapter,
        mock_currency_adapter,
        sample_bookings
):
    """Test that participants are correctly calculated"""
    # Arrange
    mock_turneo_adapter.get_bookings.return_value = sample_bookings
    mock_currency_adapter.get_exchange_rate.return_value = 1.0
    mock_currency_adapter.convert_amount.side_effect = lambda amt, rate: round(amt * rate, 2)

    # Act
    result = await booking_service.get_bookings_with_conversion(
        date(2024, 1, 15),
        Currency.EUR
    )

    # Assert
    assert result.bookings[0].participants == 2
    assert result.bookings[1].participants == 3


# ==================== UNHAPPY PATH TESTS ====================

@pytest.mark.asyncio
async def test_get_bookings_no_results(
        booking_service,
        mock_turneo_adapter,
        mock_currency_adapter
):
    """Test handling when no bookings are found"""
    # Arrange
    mock_turneo_adapter.get_bookings.return_value = SimpleBookingsResponse(results=[])

    # Act & Assert
    with pytest.raises(ResourceNotFoundException) as exc_info:
        await booking_service.get_bookings_with_conversion(
            date(2024, 1, 15),
            Currency.USD
        )

    assert "Bookings not found" in str(exc_info.value.detail)
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_get_bookings_turneo_api_error(
        booking_service,
        mock_turneo_adapter
):
    """Test handling when Turneo API fails"""
    # Arrange
    from src.middleware.exceptions import TurneoAPIException
    mock_turneo_adapter.get_bookings.side_effect = TurneoAPIException(
        "API connection failed",
        status_code=502
    )

    # Act & Assert
    with pytest.raises(TurneoAPIException) as exc_info:
        await booking_service.get_bookings_with_conversion(
            date(2024, 1, 15),
            Currency.USD
        )

    assert "Turneo API Error" in str(exc_info.value.detail)
    assert exc_info.value.status_code == 502


@pytest.mark.asyncio
async def test_get_bookings_currency_conversion_error(
        booking_service,
        mock_turneo_adapter,
        mock_currency_adapter,
        sample_bookings
):
    """Test handling when currency conversion fails"""
    # Arrange
    from src.middleware.exceptions import CurrencyConversionException
    mock_turneo_adapter.get_bookings.return_value = sample_bookings
    mock_currency_adapter.get_exchange_rate.side_effect = CurrencyConversionException(
        "Currency not supported"
    )

    # Act & Assert
    with pytest.raises(CurrencyConversionException):
        await booking_service.get_bookings_with_conversion(
            date(2024, 1, 15),
            Currency.USD
        )


# ==================== LLM SUMMARY TESTS ====================

@pytest.mark.asyncio
async def test_ai_summary_happy_path(
        booking_service,
        mock_turneo_adapter,
        mock_currency_adapter,
        mock_claude_adapter,
        sample_bookings
):
    """Test AI summary generation with valid query"""
    # Arrange
    from src.adapters.models import LLMQueryParams

    mock_claude_adapter.extract_params.return_value = LLMQueryParams(
        date="2024-01-15",
        currency=Currency.USD
    )
    mock_turneo_adapter.get_bookings.return_value = sample_bookings
    mock_currency_adapter.get_exchange_rate.return_value = 1.12
    mock_currency_adapter.convert_amount.side_effect = lambda amt, rate: round(amt * rate, 2)
    mock_claude_adapter.analyze_bookings_query.return_value = (
        "The total value of bookings on 2024-01-15 in USD is $280.00"
    )

    # Act
    result = await booking_service.get_ai_booking_summary(
        "What was the total value of bookings on 2024-01-15 in USD?"
    )

    # Assert
    assert "$280.00" in result.answer
    mock_claude_adapter.extract_params.assert_called_once()
    mock_claude_adapter.analyze_bookings_query.assert_called_once()


@pytest.mark.asyncio
async def test_ai_summary_clarification_needed(
        booking_service,
        mock_claude_adapter
):
    """Test AI summary when clarification is needed"""
    # Arrange
    from src.adapters.models import LLMQueryParams

    mock_claude_adapter.extract_params.return_value = LLMQueryParams(
        question="Sorry, could you clarify the date?"
    )

    # Act
    result = await booking_service.get_ai_booking_summary(
        "What was the total?"
    )

    # Assert
    assert "clarify the date" in result.answer


@pytest.mark.asyncio
async def test_ai_summary_missing_params(
        booking_service,
        mock_claude_adapter
):
    """Test AI summary when LLM can't extract parameters"""
    # Arrange
    from src.adapters.models import LLMQueryParams

    mock_claude_adapter.extract_params.return_value = LLMQueryParams(
        date=None,
        currency=None
    )

    # Act & Assert
    with pytest.raises(LLMException) as exc_info:
        await booking_service.get_ai_booking_summary("Random text")

    assert "problems processing your request" in str(exc_info.value.detail)