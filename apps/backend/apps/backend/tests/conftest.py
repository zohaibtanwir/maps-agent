"""
Pytest configuration and fixtures for Maps Chatbot tests.
"""

import asyncio
import pytest
import pytest_asyncio
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import StaticPool

from main import app
from core.config import settings
from database.base import Base
from database.connection import db_manager
from tools.registry import tool_registry


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def client():
    """Create a test client for the FastAPI application."""
    with TestClient(app) as client:
        yield client


@pytest_asyncio.fixture
async def test_db():
    """Create a test database session."""
    # Use in-memory SQLite for tests
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
        echo=False
    )

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create session factory
    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.fixture
def mock_google_maps_service():
    """Mock Google Maps service for testing."""
    mock_service = MagicMock()

    # Mock directions response
    mock_service.get_directions = AsyncMock(return_value={
        "origin": {
            "address": "123 Test St, Test City",
            "latitude": 40.7128,
            "longitude": -74.0060
        },
        "destination": {
            "address": "456 Demo Ave, Demo City",
            "latitude": 40.7589,
            "longitude": -73.9851
        },
        "routes": [{
            "distance_meters": 5000,
            "duration_seconds": 600,
            "duration_in_traffic_seconds": 720,
            "polyline": "test_polyline",
            "summary": "Test route via Demo Street",
            "warnings": [],
            "steps": []
        }],
        "transport_mode": "driving"
    })

    # Mock distance calculation response
    mock_service.calculate_distance_matrix = AsyncMock(return_value={
        "transport_mode": "driving",
        "results": [[{
            "origin": "123 Test St, Test City",
            "destination": "456 Demo Ave, Demo City",
            "distance_meters": 5000,
            "duration_seconds": 600,
            "duration_in_traffic_seconds": 720,
            "status": "OK"
        }]]
    })

    # Mock geocoding response
    mock_service.geocode_location = AsyncMock(return_value={
        "address": "123 Test St, Test City, State 12345",
        "latitude": 40.7128,
        "longitude": -74.0060,
        "place_id": "test_place_id"
    })

    return mock_service


@pytest.fixture
def mock_google_places_service():
    """Mock Google Places service for testing."""
    mock_service = MagicMock()

    # Mock places search response
    mock_service.search_nearby_places = AsyncMock(return_value={
        "search_location": {
            "address": "123 Test St, Test City",
            "latitude": 40.7128,
            "longitude": -74.0060
        },
        "category": "restaurant",
        "radius_meters": 5000,
        "places": [{
            "place_id": "test_place_1",
            "name": "Test Restaurant",
            "address": "789 Food St, Test City",
            "latitude": 40.7138,
            "longitude": -74.0070,
            "rating": 4.5,
            "user_ratings_total": 123,
            "price_level": 2,
            "types": ["restaurant", "food"],
            "photos": ["photo_ref_1"],
            "distance_meters": 500
        }],
        "total_results": 1
    })

    return mock_service


@pytest.fixture
def mock_claude_client():
    """Mock Claude client for testing."""
    mock_client = MagicMock()

    # Mock conversation response
    mock_response = MagicMock()
    mock_response.content = [MagicMock()]
    mock_response.content[0].text = "Test response from Claude"
    mock_response.usage.input_tokens = 50
    mock_response.usage.output_tokens = 25

    mock_client.create_conversation = AsyncMock(return_value=mock_response)
    mock_client.extract_tool_calls = MagicMock(return_value=[])
    mock_client.extract_text_content = MagicMock(return_value="Test response from Claude")

    return mock_client


@pytest.fixture
def sample_tool_parameters():
    """Sample parameters for tool testing."""
    return {
        "directions": {
            "origin": "123 Test St, Test City",
            "destination": "456 Demo Ave, Demo City",
            "mode": "driving"
        },
        "distance": {
            "origin": "123 Test St, Test City",
            "destination": "456 Demo Ave, Demo City",
            "mode": "driving"
        },
        "departure_time": {
            "origin": "123 Test St, Test City",
            "destination": "456 Demo Ave, Demo City",
            "arrival_time": "2024-12-31T15:00:00Z",
            "mode": "driving"
        },
        "places": {
            "location": "123 Test St, Test City",
            "category": "restaurant",
            "radius": 5000
        },
        "transportation_costs": {
            "origin": "123 Test St, Test City",
            "destination": "456 Demo Ave, Demo City"
        }
    }


@pytest.fixture
def sample_chat_session():
    """Sample chat session data."""
    return {
        "session_id": "test_session_123",
        "user_id": "test_user_456",
        "initial_location": "123 Test St, Test City"
    }


@pytest.fixture
def sample_chat_message():
    """Sample chat message data."""
    return {
        "message": "How do I get from Times Square to Central Park?",
        "session_id": "test_session_123",
        "user_id": "test_user_456"
    }