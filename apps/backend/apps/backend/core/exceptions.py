"""
Custom exceptions for the Maps Chatbot backend.
Provides structured error handling for different types of failures.
"""

from typing import Any, Dict, Optional


class MapsChatbotException(Exception):
    """Base exception for Maps Chatbot application."""

    def __init__(
        self,
        message: str,
        error_code: str = None,
        details: Dict[str, Any] = None,
        status_code: int = 500
    ):
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
        self.status_code = status_code
        super().__init__(self.message)


class ValidationError(MapsChatbotException):
    """Raised when input validation fails."""

    def __init__(self, message: str, field: str = None, **kwargs):
        super().__init__(message, status_code=400, **kwargs)
        if field:
            self.details["field"] = field


class AuthenticationError(MapsChatbotException):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed", **kwargs):
        super().__init__(message, status_code=401, **kwargs)


class AuthorizationError(MapsChatbotException):
    """Raised when authorization fails."""

    def __init__(self, message: str = "Access denied", **kwargs):
        super().__init__(message, status_code=403, **kwargs)


class NotFoundError(MapsChatbotException):
    """Raised when a resource is not found."""

    def __init__(self, message: str = "Resource not found", resource_type: str = None, **kwargs):
        super().__init__(message, status_code=404, **kwargs)
        if resource_type:
            self.details["resource_type"] = resource_type


class ConflictError(MapsChatbotException):
    """Raised when a resource conflict occurs."""

    def __init__(self, message: str = "Resource conflict", **kwargs):
        super().__init__(message, status_code=409, **kwargs)


class RateLimitError(MapsChatbotException):
    """Raised when rate limit is exceeded."""

    def __init__(self, message: str = "Rate limit exceeded", retry_after: int = None, **kwargs):
        super().__init__(message, status_code=429, **kwargs)
        if retry_after:
            self.details["retry_after"] = retry_after


class ExternalAPIError(MapsChatbotException):
    """Raised when external API calls fail."""

    def __init__(
        self,
        message: str,
        api_name: str,
        api_status_code: int = None,
        api_response: Dict[str, Any] = None,
        **kwargs
    ):
        super().__init__(message, status_code=502, **kwargs)
        self.details.update({
            "api_name": api_name,
            "api_status_code": api_status_code,
            "api_response": api_response
        })


class LLMError(ExternalAPIError):
    """Raised when LLM interactions fail."""

    def __init__(self, message: str, model: str = None, **kwargs):
        super().__init__(message, api_name="claude", **kwargs)
        if model:
            self.details["model"] = model


class GoogleMapsError(ExternalAPIError):
    """Raised when Google Maps API calls fail."""

    def __init__(self, message: str, api_endpoint: str = None, **kwargs):
        super().__init__(message, api_name="google_maps", **kwargs)
        if api_endpoint:
            self.details["api_endpoint"] = api_endpoint


class DatabaseError(MapsChatbotException):
    """Raised when database operations fail."""

    def __init__(self, message: str, operation: str = None, **kwargs):
        super().__init__(message, status_code=500, **kwargs)
        if operation:
            self.details["operation"] = operation


class ToolExecutionError(MapsChatbotException):
    """Raised when tool execution fails."""

    def __init__(
        self,
        message: str,
        tool_name: str,
        tool_parameters: Dict[str, Any] = None,
        **kwargs
    ):
        super().__init__(message, status_code=500, **kwargs)
        self.details.update({
            "tool_name": tool_name,
            "tool_parameters": tool_parameters
        })


class WebSocketError(MapsChatbotException):
    """Raised when WebSocket operations fail."""

    def __init__(self, message: str, connection_id: str = None, **kwargs):
        super().__init__(message, status_code=500, **kwargs)
        if connection_id:
            self.details["connection_id"] = connection_id


class ConfigurationError(MapsChatbotException):
    """Raised when configuration is invalid or missing."""

    def __init__(self, message: str, setting_name: str = None, **kwargs):
        super().__init__(message, status_code=500, **kwargs)
        if setting_name:
            self.details["setting_name"] = setting_name