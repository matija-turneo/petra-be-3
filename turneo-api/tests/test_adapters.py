import pytest
from unittest.mock import AsyncMock, Mock, patch
import httpx
from decimal import Decimal

from src.adapters.turneo_adapter import TurneoAdapter
from src.adapters.currency_adapter import CurrencyAdapter
from src.adapters.claude_adapter import ClaudeAdapter
from src.config import Settings
from src.middleware.exceptions import (
    TurneoAPIException,
    CurrencyConversionException,
    LLMException
)


@pytest.fixture
def mock_settings():
    """Create mock settings"""
    settings = Mock(spec=Settings)
    settings.turneo_api_url = "https://api.turneo.test"
    settings.turneo_api_key = "test_key"
    settings.turneo_api_timeout = 30
    settings.currency_api_timeout = 10
    settings.claude_api_key = "test_claude_key"
    settings.claude_model = "claude-3-sonnet-20240229"
    settings.claude_tokens = 500
    settings.claude_temperature = 0.3
    return settings


# ==================== TURNEO ADAPTER TESTS ====================

@pytest.mark.asyncio
async def test_turneo_get_bookings_success(mock_settings):
    """Test successful booking fetch from Turneo API"""
    # Arrange
    adapter = TurneoAdapter(mock_settings)
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "results": [
            {
                "bookingCode": "BK001",
                "rateName": "Standard",
                "localTime": "2024-01-15T10:00:00",
                "time": "10:00",
                "ratesQuantity": [{"quantity": 2}],
                "finalPrice": {"amount": "100.00", "currency": "EUR"},
                "experience": {"name": "City Tour"}
            }
        ]
    }

    with patch('httpx.AsyncClient') as mock_client:
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(
            return_value=mock_response
        )

        # Act
        result = await adapter.get_bookings("2024-01-15", "2024-01-16")

        # Assert
        assert len(result.results) == 1
        assert result.results[0].bookingCode == "BK001"
        assert result.results[0].finalPrice.amount == Decimal("100.00")


@pytest.mark.asyncio
async def test_turneo_get_bookings_api_error(mock_settings):
    """Test Turneo API error handling"""
    # Arrange
    adapter = TurneoAdapter(mock_settings)
    mock_response = Mock()
    mock_response.status_code = 500
    mock_response.reason_phrase = "Internal Server Error"

    with patch('httpx.AsyncClient') as mock_client:
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(
            return_value=mock_response
        )

        # Act & Assert
        with pytest.raises(TurneoAPIException) as exc_info:
            await adapter.get_bookings("2024-01-15", "2024-01-16")

        assert "status code 500" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_turneo_get_bookings_network_error(mock_settings):
    """Test Turneo API network error handling"""
    # Arrange
    adapter = TurneoAdapter(mock_settings)

    with patch('httpx.AsyncClient') as mock_client:
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(
            side_effect=httpx.TimeoutException("Connection timeout")
        )

        # Act & Assert
        with pytest.raises(TurneoAPIException):
            await adapter.get_bookings("2024-01-15", "2024-01-16")


# ==================== CURRENCY ADAPTER TESTS ====================

@pytest.mark.asyncio
async def test_currency_get_exchange_rate_success(mock_settings):
    """Test successful exchange rate fetch"""
    # Arrange
    adapter = CurrencyAdapter(mock_settings)
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "rates": {
            "USD": 1.12,
            "GBP": 0.86
        }
    }

    with patch('httpx.AsyncClient') as mock_client:
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(
            return_value=mock_response
        )

        # Act
        rate = await adapter.get_exchange_rate("EUR", "USD")

        # Assert
        assert rate == 1.12


@pytest.mark.asyncio
async def test_currency_same_currency_returns_one(mock_settings):
    """Test that same currency conversion returns 1.0"""
    # Arrange
    adapter = CurrencyAdapter(mock_settings)

    # Act
    rate = await adapter.get_exchange_rate("USD", "USD")

    # Assert
    assert rate == 1.0


@pytest.mark.asyncio
async def test_currency_api_error(mock_settings):
    """Test currency API error handling"""
    # Arrange
    adapter = CurrencyAdapter(mock_settings)
    mock_response = Mock()
    mock_response.status_code = 404

    with patch('httpx.AsyncClient') as mock_client:
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(
            return_value=mock_response
        )

        # Act & Assert
        with pytest.raises(CurrencyConversionException):
            await adapter.get_exchange_rate("EUR", "USD")


@pytest.mark.asyncio
async def test_currency_unsupported_currency(mock_settings):
    """Test handling of unsupported currency"""
    # Arrange
    adapter = CurrencyAdapter(mock_settings)
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "rates": {
            "USD": 1.12
        }
    }

    with patch('httpx.AsyncClient') as mock_client:
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(
            return_value=mock_response
        )

        # Act & Assert
        with pytest.raises(CurrencyConversionException) as exc_info:
            await adapter.get_exchange_rate("EUR", "XXX")

        assert "not found in exchange rates" in str(exc_info.value.detail)


def test_currency_convert_amount(mock_settings):
    """Test amount conversion"""
    # Arrange
    adapter = CurrencyAdapter(mock_settings)

    # Act
    result = adapter.convert_amount(100.0, 1.12)

    # Assert
    assert result == 112.0


def test_currency_convert_amount_negative_error(mock_settings):
    """Test that negative amounts raise error"""
    # Arrange
    adapter = CurrencyAdapter(mock_settings)

    # Act & Assert
    with pytest.raises(CurrencyConversionException):
        adapter.convert_amount(-100.0, 1.12)


# ==================== CLAUDE ADAPTER TESTS ====================

@pytest.mark.asyncio
async def test_claude_extract_params_success(mock_settings):
    """Test successful parameter extraction"""
    # Arrange
    adapter = ClaudeAdapter(mock_settings)
    mock_response = Mock()
    mock_response.content = [
        Mock(text='{"date": "2024-01-15", "currency": "USD"}')
    ]

    with patch.object(adapter.client.messages, 'create', return_value=mock_response):
        # Act
        result = await adapter.extract_params(
            "What was the total on 2024-01-15 in USD?"
        )

        # Assert
        assert result.date == "2024-01-15"
        assert result.currency.value == "USD"


@pytest.mark.asyncio
async def test_claude_extract_params_needs_clarification(mock_settings):
    """Test parameter extraction when clarification needed"""
    # Arrange
    adapter = ClaudeAdapter(mock_settings)
    mock_response = Mock()
    mock_response.content = [
        Mock(text='{"question": "Could you specify the date?"}')
    ]

    with patch.object(adapter.client.messages, 'create', return_value=mock_response):
        # Act
        result = await adapter.extract_params("What was the total?")

        # Assert
        assert result.question == "Could you specify the date?"
        assert result.date is None


@pytest.mark.asyncio
async def test_claude_analyze_bookings_success(mock_settings):
    """Test successful booking analysis"""
    # Arrange
    adapter = ClaudeAdapter(mock_settings)
    mock_response = Mock()
    mock_response.content = [
        Mock(text="The total value is $280.00")
    ]

    with patch.object(adapter.client.messages, 'create', return_value=mock_response):
        # Act
        result = await adapter.analyze_bookings_query(
            "What was the total?",
            '{"bookings": []}'
        )

        # Assert
        assert "$280.00" in result


@pytest.mark.asyncio
async def test_claude_api_error(mock_settings):
    """Test Claude API error handling"""
    # Arrange
    adapter = ClaudeAdapter(mock_settings)

    with patch.object(adapter.client.messages, 'create', side_effect=Exception("API Error")):
        # Act & Assert
        with pytest.raises(LLMException):
            await adapter.extract_params("test query")