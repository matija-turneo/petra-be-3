import json
import logging
from datetime import date, timedelta
from typing import List

from src.adapters import claude_adapter
from src.adapters.currency_adapter import CurrencyAdapter
from src.adapters.claude_adapter import ClaudeAdapter
from src.adapters.models import LLMQueryParams
from src.adapters.turneo_adapter import TurneoAdapter
from src.entrypoints.models import Currency, BookingsResponse, BookingSummary, BookingItem, LLMQueryResponse
from src.middleware.exceptions import ResourceNotFoundException, LLMException

logger = logging.getLogger(__name__)


class BookingService:
    """Service for processing booking data"""

    def __init__(
            self,
            turneo_adapter: TurneoAdapter,
            currency_adapter: CurrencyAdapter,
            claude_adapter: ClaudeAdapter,
    ):
        """
        Initialize booking service

        Args:
            turneo_adapter: Adapter for fetching booking data
            currency_adapter: Adapter for currency conversion
            claude_adapter: Adapter for Claude
        """
        self.turneo_adapter = turneo_adapter
        self.currency_adapter = currency_adapter
        self.claude_adapter = claude_adapter

    async def get_bookings_with_conversion(
            self,
            booking_date: date,
            target_currency: Currency
    ) -> BookingsResponse:
        """
        Fetch bookings and convert prices to requested currency

        Args:
            booking_date: Booking date
            target_currency: Target currency code

        Returns:
            BookingsResponse with converted prices and summary
        """
        logger.info(
            f"Processing bookings for date={booking_date.isoformat()}, "
            f"currency={target_currency.value}"
        )

        # Fetch bookings
        bookings_data = await self.turneo_adapter.get_bookings(str(booking_date), str(booking_date + timedelta(days=1)))

        # Handle empty results
        if not bookings_data.results:
            logger.info(f"No bookings found for date={booking_date.isoformat()}")
            raise ResourceNotFoundException("Bookings not found for date {}".format(booking_date))

        # Get original currency from first booking, assuming all currencies are equal
        original_currency = bookings_data.results[0].finalPrice.currency

        # Fetch exchange rate if conversion needed
        exchange_rate = 1.0
        if original_currency != target_currency:
            exchange_rate = await self.currency_adapter.get_exchange_rate(
                original_currency,
                target_currency
            )

        # Process bookings into response format
        processed_bookings: List[BookingItem] = []
        total_converted = 0.0

        for booking in bookings_data.results:
            original_price = float(booking.finalPrice.amount)
            converted_price = self.currency_adapter.convert_amount(
                original_price,
                exchange_rate
            )
            total_converted += converted_price

            processed_bookings.append(BookingItem(
                booking_code=booking.bookingCode,
                experience_name=booking.experience.name,
                rate_name=booking.rateName,
                booking_datetime=booking.localTime,
                participants=booking.total_participants,
                total_price_original=original_price,
                original_currency=original_currency,
                total_price_requested=converted_price,
                requested_currency=target_currency.value
            ))

        # Create summary
        summary = BookingSummary(
            total_original=round(bookings_data.total_price, 2),
            original_currency=original_currency,
            total_requested=round(total_converted, 2),
            requested_currency=target_currency.value,
            number_of_bookings=len(processed_bookings)
        )

        logger.info(
            f"Processed {len(processed_bookings)} bookings | "
            f"Total: {summary.total_original} {original_currency} = "
            f"{summary.total_requested} {target_currency.value}"
        )

        return BookingsResponse(
            bookings=processed_bookings,
            summary=summary
        )

    async def get_ai_booking_summary(
            self,
            query: str
    ) -> LLMQueryResponse:
        """
        Extract query from string user input, fetch bookings,
        convert prices to requested currency and generate AI summary.

        Args:
            query: User input

        Returns:
            answer: response from AI service
        """

        query_params = await self.claude_adapter.extract_params(query)
        logger.info(query_params)

        if query_params.question is not None:
            return LLMQueryResponse(answer=query_params.question)

        if query_params.date is None or query_params.date is None:
            raise LLMException("LLM had problems processing your request, please try to rewrite your query")

        bookings = await self.get_bookings_with_conversion(date.fromisoformat(query_params.date), query_params.currency)

        ai_response = await self.claude_adapter.analyze_bookings_query(query, bookings.model_dump_json())

        return LLMQueryResponse(answer=ai_response)
