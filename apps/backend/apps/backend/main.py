"""
Main FastAPI application for the Maps Chatbot backend.
Sets up the API server, middleware, routing, and error handling.
"""

import time
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from core.config import settings
from core.logging import configure_logging, get_logger, log_api_request
from core.exceptions import (
    MapsChatbotException,
    ValidationError,
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    RateLimitError,
    ExternalAPIError
)
from models.responses import ErrorResponse


# Configure logging on import
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan context manager.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info(
        "Starting Maps Chatbot API",
        version="1.0.0",
        environment=settings.environment,
        debug=settings.debug
    )

    try:
        # Initialize database connections
        from database.connection import init_database
        await init_database()
        logger.info("Database initialized successfully")

        # TODO: Initialize Redis connections
        # TODO: Verify external API credentials

    except Exception as e:
        logger.error("Failed to initialize services", error=str(e))
        raise

    yield

    # Shutdown
    logger.info("Shutting down Maps Chatbot API")
    try:
        # Close database connections
        from database.connection import close_database
        await close_database()
        logger.info("Database connections closed")

        # TODO: Close Redis connections
    except Exception as e:
        logger.error("Error during shutdown", error=str(e))


# Create FastAPI application
app = FastAPI(
    title="Maps Chatbot API",
    description="AI-powered conversational maps assistant with location services and route planning",
    version="1.0.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """
    Middleware for logging API requests and measuring response times.
    """
    start_time = time.time()

    # Log request start
    logger.info(
        "API request started",
        method=request.method,
        path=request.url.path,
        client_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )

    try:
        response = await call_next(request)
        duration = time.time() - start_time

        # Log successful request
        log_api_request(
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration=duration,
            user_id=getattr(request.state, "user_id", None)
        )

        return response

    except Exception as e:
        duration = time.time() - start_time

        # Log failed request
        log_api_request(
            method=request.method,
            path=request.url.path,
            status_code=500,
            duration=duration,
            error=str(e)
        )

        raise


@app.exception_handler(MapsChatbotException)
async def maps_chatbot_exception_handler(request: Request, exc: MapsChatbotException):
    """Handle custom application exceptions."""
    logger.error(
        "Application exception",
        error_code=exc.error_code,
        message=exc.message,
        details=exc.details,
        path=request.url.path
    )

    return Response(
        content=ErrorResponse(
            error_code=exc.error_code,
            message=exc.message,
            details=exc.details
        ).model_dump_json(),
        status_code=exc.status_code,
        media_type="application/json"
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    logger.warning(
        "Validation error",
        errors=exc.errors(),
        path=request.url.path
    )

    return Response(
        content=ErrorResponse(
            error_code="VALIDATION_ERROR",
            message="Request validation failed",
            details={"validation_errors": exc.errors()}
        ).model_dump_json(),
        status_code=422,
        media_type="application/json"
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions."""
    logger.warning(
        "HTTP exception",
        status_code=exc.status_code,
        detail=exc.detail,
        path=request.url.path
    )

    return Response(
        content=ErrorResponse(
            error_code="HTTP_ERROR",
            message=exc.detail or "HTTP error occurred",
            details={"status_code": exc.status_code}
        ).model_dump_json(),
        status_code=exc.status_code,
        media_type="application/json"
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(
        "Unexpected exception",
        error=str(exc),
        type=type(exc).__name__,
        path=request.url.path,
        exc_info=True
    )

    return Response(
        content=ErrorResponse(
            error_code="INTERNAL_ERROR",
            message="An unexpected error occurred",
            details={"error_type": type(exc).__name__} if settings.debug else {}
        ).model_dump_json(),
        status_code=500,
        media_type="application/json"
    )


# Health check endpoints
@app.get("/", tags=["Health"])
async def root():
    """Root endpoint with basic service information."""
    return {
        "service": "Maps Chatbot API",
        "version": "1.0.0",
        "status": "healthy",
        "docs_url": "/docs" if settings.debug else None
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0"
    }


@app.get("/health/detailed", tags=["Health"])
async def detailed_health_check():
    """Detailed health check with external service status."""
    # TODO: Add checks for:
    # - Database connectivity
    # - Redis connectivity
    # - External API availability (Google Maps, Claude)

    checks = {
        "database": "healthy",  # TODO: Implement actual check
        "redis": "healthy",     # TODO: Implement actual check
        "claude_api": "healthy", # TODO: Implement actual check
        "google_maps_api": "healthy" # TODO: Implement actual check
    }

    overall_status = "healthy" if all(status == "healthy" for status in checks.values()) else "degraded"

    return {
        "status": overall_status,
        "timestamp": time.time(),
        "version": "1.0.0",
        "checks": checks
    }


# Import and include API routers
from api.chat import router as chat_router
from api.tools import router as tools_router
from api.websocket import router as websocket_router

app.include_router(chat_router, prefix="/api/v1/chat", tags=["Chat"])
app.include_router(tools_router, prefix="/api/v1/tools", tags=["Tools"])
app.include_router(websocket_router, prefix="/api/v1/ws", tags=["WebSocket"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_config=None  # Use our custom logging configuration
    )