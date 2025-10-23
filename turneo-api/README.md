# Turneo Booking API

A Python API service that fetches booking data from Turneo API and provides LLM-powered summaries.

## Quick Start 

**Option 1: Docker (Recommended)**
```bash
# 1. Download and setup
cd turneo-api
# Edit .env with your API keys

# 2. Run with Docker
docker-compose up -d

# 3. Test
curl http://localhost:8080/ping
```

**Option 2: Local Python**

Used python 3.11 or higher
```bash
# 1. Setup
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
# Edit .env with your API keys

# 2. Run
python main.py

# 3. Test
curl http://localhost:8080/ping
```

**Access the API:**
- API: http://localhost:8080
- Interactive Docs: http://localhost:8080/docs

## Example Requests

**Get Bookings:**
```bash
curl "http://localhost:8080/bookings?date=2024-01-15&currency=USD"
```

**Ask LLM:**
```bash
curl -X POST "http://localhost:8080/bookings/summary" \
  -H "Content-Type: application/json" \
  -d '{"query": "What was the total value of bookings on 2024-01-15 in USD?"}'
```

---

## Prerequisites

- Python 3.13 or higher
- pip (Python package manager)
- Docker and Docker Compose (optional, for containerized deployment)


# Development

## Running in Development Mode

```bash
# With auto-reload
uvicorn main:app --reload --host 0.0.0.0 --port 8080
```


## Testing

### Install Test Dependencies

```bash
pip install -r requirements.txt
```

This includes:
- `pytest` - Testing framework
- `pytest-asyncio` - Async test support
- `pytest-cov` - Coverage reporting
- `pytest-mock` - Mocking support

### Running Tests

**Run all tests:**
```bash
pytest tests/
```


## Endpoints

### Ping

**GET** `/ping`

Check if the API is alive.

Response:
```json
{
  "message": "Hi, I am indeed alive. Thank you for checking up on me dear human."
}
```

### 1. Simple Booking Endpoint

**GET** `/bookings`

Query Parameters:
- `date` (required): Booking date in YYYY-MM-DD format (validated as proper date)
- `currency` (required): Target currency code - must be one of the supported currencies

**Supported Currencies:**
USD, EUR, GBP, JPY, AUD

Example Request:
```bash
curl "http://localhost:8080/bookings?date=2024-01-15&currency=USD"
```

**Validation:**
- Date must be valid (e.g., 2024-02-30 will be rejected)
- Currency must be from the supported list (e.g., "XXX" will be rejected)
- Both parameters are required (cannot be null or empty)

Response:
```json
{
  "bookings": [
    {
      "booking_code": "BK001",
      "experience_name": "City Tour",
      "rate_name": "Standard",
      "booking_datetime": "2024-01-15T10:00:00",
      "participants": 2,
      "total_price_original": 100.00,
      "original_currency": "EUR",
      "total_price_requested": 110.50,
      "requested_currency": "USD"
    }
  ],
  "summary": {
    "total_original": 100.00,
    "original_currency": "EUR",
    "total_requested": 110.50,
    "requested_currency": "USD",
    "number_of_bookings": 1
  }
}
```

### 2. LLM Summary Endpoint

**POST** `/bookings/summary`

Ask natural language questions about booking data. The AI will automatically extract the date and currency from your query, fetch the relevant data, and provide an answer.

Request Body:
```json
{
  "query": "What was the total value of bookings on 2024-01-15 in USD?"
}
```

Example Requests:
```bash
# Total value query
curl -X POST "http://localhost:8080/bookings/summary" \
  -H "Content-Type: application/json" \
  -d '{"query": "What was the total value of bookings on 2024-01-15 in USD?"}'

**Query Requirements:**
- Must include a date and currency
- Can ask about: totals.

Response:
```json
{
  "query": "What was the total value of bookings on 2024-01-15 in USD?",
  "answer": "Based on the booking data for January 15, 2024, the total value of bookings in USD is $1,250.50. This includes 5 bookings with a total of 12 participants across various experiences."
}
```

**How it works:**
1. AI extracts the date and currency from your natural language query
2. Fetches booking data from Turneo API for that date
3. Converts prices to the requested currency
4. Uses AI to analyze the data and answer your specific question


### Example Error Scenarios

**Invalid Date Format:**
```bash
curl "http://localhost:8080/bookings?date=invalid&currency=USD"
```
Response (422):
```json
{
  "error": "Unprocessable Entity",
  "error_code": "VALIDATION_ERROR",
  "detail": "Request validation failed",
  "status_code": 422,
  "timestamp": "2024-01-15T10:30:00Z",
  "path": "/bookings",
  "extra": {
    "validation_errors": [
      {
        "field": "query.date",
        "message": "Input should be a valid date",
        "type": "date_parsing"
      }
    ]
  }
}
```

**Unsupported Currency:**
```bash
curl "http://localhost:8080/bookings?date=2024-01-15&currency=XXX"
```
Response (422):
```json
{
  "error": "Unprocessable Entity",
  "error_code": "VALIDATION_ERROR",
  "detail": "Request validation failed",
  "status_code": 422,
  "extra": {
    "validation_errors": [
      {
        "field": "query.currency",
        "message": "Input should be 'USD', 'EUR', 'GBP'...",
        "type": "enum"
      }
    ]
  }
}
```

**Resource not found:**
```bash
curl "http://localhost:8080/bookings?date=2025-12-30&currency=USD"
```
Response (404):
```json
{
  "error": "Not Found",
  "error_code": "RESOURCE_NOT_FOUND",
  "detail": "Bookings not found for date 2025-12-30 not found",
  "status_code": 404,
  "timestamp": "2024-01-15T10:30:00Z",
  "path": "/bookings",
  "extra": {
    "resource": "Bookings not found for date 2025-12-30",
    "identifier":null
  }
}
```

---

## Future Improvements for Production

This is a demonstration/assignment project. For a production-ready solution, these are proposed enhancements:

### Technical improvements
- **Integration Test Setup**: Add integration tests that spin up the full stack (API + external mocks)
- **Dependency Management**: Add a modern dependency management tool like Poetry.
- **Rate Limiting**: Implement rate limiting for exposed endpoints.
- **Authentication**: Implement authentication mechanisms for using the API to secure it from unauthorized visitors.
- **Cacheing**: Implement cache options for frequent requests.
- **Async Tasks**: Introduce async task queues for long-running queries.
- **Centralized Logging**: Integrate with ELK Stack (Elasticsearch, Logstash, Kibana) or Grafana Loki for log aggregation and search
- **Metrics Collection**: Add Prometheus metrics for request rates, latency percentiles, error rates
- **APM Integration**: Use tools like New Relic, DataDog, or Sentry for application performance monitoring
- **Alerting**: Set up PagerDuty/Opsgenie alerts for critical errors, high latency, or service downtime
- **Health Checks**: Implement proper health endpoints that check database connections, external API availability, etc.
- **Circuit Breaker Pattern**: Fail fast when external services are down (using libraries like `pybreaker`)
- **Retry Logic**: Exponential backoff for transient failures (using `tenacity`)
- **Request Timeouts**: Proper timeout configuration for all external calls
- **API Versioning**: `/v1/`, `/v2/` endpoints for backward compatibility
- **Analytics Events**: Track user behavior with Segment/Amplitude


### AI & LLM Enhancements
- **Specialized AI Agent with Tools**:
  - Replace simple LLM call with agentic architecture (LangChain, AutoGPT, or custom)
  - Provide tools/functions the agent can call:
    - `get_bookings_by_date()` - Fetch specific date data
    - `calculate_total()` - Compute totals for date ranges
    - `get_top_experiences()` - Find most popular experiences
    - `compare_periods()` - Compare different time periods
    - `forecast_bookings()` - Predict future bookings
  - Agent decides which tools to use based on the query
  - Multi-step reasoning for complex queries
- **Function Calling**: Use OpenAI function calling for structured tool usage
- **Memory/Context**: Maintain conversation history for follow-up questions
- **Confidence Scores**: Return confidence level with each answer
- **Fallback Strategies**: Graceful degradation when AI can't answer

### Testing & Quality
- **Load Testing**: Use Locust/k6 to test system under load
- **Security Scanning**: Regular vulnerability scans with Snyk/Trivy

