import logging

from anthropic import Anthropic

from src.adapters.models import LLMQueryParams, parse_LLM_query_params
from src.config import Settings
from src.entrypoints.models import Currency
from src.middleware.exceptions import LLMException

logger = logging.getLogger(__name__)


class ClaudeAdapter:
    """Adapter for interacting with OpenAI API"""

    def __init__(self, settings: Settings):
        self.client = Anthropic(api_key=settings.claude_api_key)
        self.model = settings.claude_model
        self.max_tokens = settings.claude_tokens
        self.temperature = settings.claude_temperature

    async def extract_params(self, query: str) -> LLMQueryParams:
        """
        Use AI to extract query parameters from user input

        Args:
            query: User's question about bookings

        Returns:
            date: Date in YYYY-MM-DD format

        Raises:
            LLMException: If API request fails
        """
        try:
            system_prompt = (
                    """
                    You are a helpful assistant that analyzes users input. 
                    Extract date in format YYYY-MM-DD and requested currency with normalized values: """
                    + str(list(Currency)) +
                    """
                    If the data doesn't contain the needed information, say so clearly and pose a question.
                    Output should solely be a json like this one: 
                        {
                            "date": "2025-05-15",
                            "currency": "USD"
                        }
                    If a question is asked, then output should be:
                        {
                            "question": "Sorry, could you clarify the date?"
                        }
                    """

            )

            user_prompt = (
                f"User input: {query}\n\n"
                f"Answer based on the data above. "
            )

            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[
                    {
                        "role": "assistant",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": user_prompt,
                    },
                ]
            )

            logger.info(f"Response: {response}")

            llm_query = parse_LLM_query_params(response.content[0].text.strip())
            logger.info(f"LLM query: {llm_query}")

            return llm_query

        except Exception as e:
            raise LLMException(f"Unexpected error: {str(e)}")

    async def analyze_bookings_query(self, query: str, bookings_data: str) -> str:
        """
        Use AI to answer questions about booking data

        Args:
            query: User's question about bookings
            bookings_data: Complete booking data context

        Returns:
            AI-generated answer to the query

        Raises:
            LLMException: If API request fails
        """
        try:
            system_prompt = (
                    """
                    You are a helpful assistant that analyzes bookings based on user input.
                    Answer the users query directly with a concise one sentence answer. 
                    Bookings are:
                    """
                    + bookings_data
            )

            user_prompt = (
                f"User input: {query}\n\n"
                f"Answer based on the data above. "
            )

            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[
                    {
                        "role": "assistant",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": user_prompt,
                    },
                ]
            )

            return response.content[0].text.strip()

        except Exception as e:
            raise LLMException(f"Unexpected error: {str(e)}")
