import logging

import httpx

from src.config import Settings
from src.middleware.exceptions import TurneoAPIException
from src.adapters.models import parse_simple_bookings, SimpleBookingsResponse

logger = logging.getLogger(__name__)


class TurneoAdapter:
    """Adapter for interacting with Turneo API"""

    def __init__(self, settings: Settings):
        self.base_url = settings.turneo_api_url
        self.api_key = settings.turneo_api_key
        self.timeout = settings.turneo_api_timeout
        self.headers = {
            "x-api-key": f"{self.api_key}",
            "Content-Type": "application/json"
        }

    async def get_bookings(self, from_date: str, to_date: str) -> SimpleBookingsResponse:
        """
        Fetch bookings from Turneo API for a specific date

        Args:
            from_date: Date in YYYY-MM-DD format
            to_date: Date in YYYY-MM-DD format

        Returns:
            Response containing list of bookings

        Raises:
            TurneoAPIException: If API request fails
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/bookings",
                    headers=self.headers,
                    params={"startTime[gte]": from_date, "startTime[lte]": to_date,}
                )

                if response.status_code != 200:
                    raise TurneoAPIException(f"Request towards Turneo API failed with status code {response.status_code} and reason {response.reason_phrase}")

                return parse_simple_bookings(response.json())

            except Exception as e:
                raise TurneoAPIException(f"Request towards Turneo API failed: {str(e)}")
