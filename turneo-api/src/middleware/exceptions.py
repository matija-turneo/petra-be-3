from fastapi import HTTPException, status
from typing import Any, Dict, Optional


class APIException(HTTPException):
    """Base exception for all API errors"""

    def __init__(
            self,
            status_code: int,
            detail: str,
            error_code: str,
            extra: Optional[Dict[str, Any]] = None
    ):
        super().__init__(status_code=status_code, detail=detail)
        self.error_code = error_code
        self.extra = extra or {}


class ValidationError(APIException):
    """Raised when input validation fails"""

    def __init__(self, detail: str, field: Optional[str] = None):
        extra = {"field": field} if field else {}
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
            error_code="VALIDATION_ERROR",
            extra=extra
        )


class DateValidationError(ValidationError):
    """Raised when date validation fails"""

    def __init__(self, detail: str = "Invalid date format"):
        super().__init__(detail=detail, field="date")


class CurrencyValidationError(ValidationError):
    """Raised when currency validation fails"""

    def __init__(self, detail: str, invalid_currency: Optional[str] = None):
        super().__init__(detail=detail, field="currency")
        if invalid_currency:
            self.extra["invalid_currency"] = invalid_currency


class TurneoAPIException(APIException):
    """Raised when Turneo API returns an error"""

    def __init__(self, detail: str, status_code: Optional[int] = None):
        super().__init__(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Turneo API Error: {detail}",
            error_code="TURNEO_API_ERROR",
            extra={"turneo_status_code": status_code} if status_code else {}
        )


class CurrencyConversionException(APIException):
    """Raised when currency conversion fails"""

    def __init__(self, detail: str, from_currency: Optional[str] = None, to_currency: Optional[str] = None):
        extra = {}
        if from_currency:
            extra["from_currency"] = from_currency
        if to_currency:
            extra["to_currency"] = to_currency

        super().__init__(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Currency Conversion Error: {detail}",
            error_code="CURRENCY_CONVERSION_ERROR",
            extra=extra
        )


class LLMException(APIException):
    """Raised when LLM API returns an error"""

    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LLM API Error: {detail}",
            error_code="LLM_API_ERROR"
        )


class ResourceNotFoundException(APIException):
    """Raised when requested resource is not found"""

    def __init__(self, resource: str, identifier: Optional[str] = None):
        detail = f"{resource} not found"
        if identifier:
            detail += f": {identifier}"

        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail,
            error_code="RESOURCE_NOT_FOUND",
            extra={"resource": resource, "identifier": identifier}
        )
