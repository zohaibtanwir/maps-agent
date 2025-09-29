"""
Logging configuration for the Maps Chatbot backend.
Provides structured logging with different output formats for development and production.
"""

import sys
import logging
from typing import Any, Dict
import structlog
from structlog.stdlib import LoggerFactory
from rich.logging import RichHandler

from .config import settings


def configure_logging() -> None:
    """Configure structured logging for the application."""

    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="ISO"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Configure standard logging
    if settings.is_development:
        # Rich handler for development (colored output)
        handler = RichHandler(
            rich_tracebacks=True,
            markup=True,
            show_path=True,
            show_time=True,
        )
        formatter = structlog.stdlib.ProcessorFormatter(
            processor=structlog.dev.ConsoleRenderer(colors=True),
        )
    else:
        # JSON formatter for production
        handler = logging.StreamHandler(sys.stdout)
        formatter = structlog.stdlib.ProcessorFormatter(
            processor=structlog.processors.JSONRenderer(),
        )

    handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.log_level))
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Reduce verbosity of external libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)


def get_logger(name: str = None) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


class LoggingMixin:
    """Mixin class to add logging capability to any class."""

    @property
    def logger(self) -> structlog.stdlib.BoundLogger:
        """Get logger for this class."""
        return get_logger(self.__class__.__name__)


def log_api_request(
    method: str,
    path: str,
    status_code: int,
    duration: float,
    user_id: str = None,
    **kwargs: Any
) -> None:
    """Log API request details."""
    logger = get_logger("api")

    log_data = {
        "method": method,
        "path": path,
        "status_code": status_code,
        "duration_ms": round(duration * 1000, 2),
        "user_id": user_id,
        **kwargs
    }

    if status_code >= 500:
        logger.error("API request failed", **log_data)
    elif status_code >= 400:
        logger.warning("API request error", **log_data)
    else:
        logger.info("API request completed", **log_data)


def log_tool_execution(
    tool_name: str,
    duration: float,
    success: bool,
    error_message: str = None,
    **kwargs: Any
) -> None:
    """Log tool execution details."""
    logger = get_logger("tools")

    log_data = {
        "tool_name": tool_name,
        "duration_ms": round(duration * 1000, 2),
        "success": success,
        "error_message": error_message,
        **kwargs
    }

    if success:
        logger.info("Tool executed successfully", **log_data)
    else:
        logger.error("Tool execution failed", **log_data)


def log_llm_interaction(
    model: str,
    input_tokens: int,
    output_tokens: int,
    duration: float,
    success: bool,
    error_message: str = None,
    **kwargs: Any
) -> None:
    """Log LLM interaction details."""
    logger = get_logger("llm")

    log_data = {
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "duration_ms": round(duration * 1000, 2),
        "success": success,
        "error_message": error_message,
        **kwargs
    }

    if success:
        logger.info("LLM interaction completed", **log_data)
    else:
        logger.error("LLM interaction failed", **log_data)