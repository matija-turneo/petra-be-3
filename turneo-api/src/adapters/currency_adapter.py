import httpx

from src.config import Settings
from src.middleware.exceptions import CurrencyConversionException


class CurrencyAdapter:
    """Adapter for currency conversion"""

    BASE_URL = "https://api.exchangerate-api.com/v4/latest"

    def __init__(self, settings: Settings):
        self.timeout = settings.currency_api_timeout

    async def get_exchange_rate(self, from_currency: str, to_currency: str) -> float:
        """
        Get exchange rate between two currencies

        Args:
            from_currency: Source currency code (e.g., 'USD')
            to_currency: Target currency code (e.g., 'EUR')

        Returns:
            Exchange rate as float

        Raises:
            CurrencyConversionException: If conversion fails
        """
        if from_currency == to_currency:
            return 1.0

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.BASE_URL}/{from_currency}")

                if response.status_code != 200:
                    raise CurrencyConversionException(
                        f"Unexpected status code: {response.status_code}",
                        from_currency=from_currency,
                        to_currency=to_currency
                    )

                data = response.json()

                if to_currency not in data.get("rates", {}):
                    raise CurrencyConversionException(
                        f"Currency '{to_currency}' not found in exchange rates",
                        to_currency=to_currency
                    )

                return float(data["rates"][to_currency])

            except Exception as e:
                raise CurrencyConversionException(f"Request failed: {str(e)}")

    def convert_amount(self, amount: float, exchange_rate: float) -> float:
        """
        Convert amount using exchange rate

        Args:
            amount: Amount to convert
            exchange_rate: Exchange rate to apply

        Returns:
            Converted amount rounded to 2 decimals
        """
        if amount < 0:
            raise CurrencyConversionException("Amount cannot be negative")

        return round(amount * exchange_rate, 2)