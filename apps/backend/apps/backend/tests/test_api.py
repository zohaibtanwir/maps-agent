"""
Tests for the FastAPI endpoints.
"""

import pytest
import json
from unittest.mock import patch, AsyncMock

from fastapi.testclient import TestClient


class TestHealthEndpoints:
    """Test health check endpoints."""

    def test_root_endpoint(self, client):
        """Test root endpoint."""
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "Maps Chatbot API"
        assert data["version"] == "1.0.0"
        assert data["status"] == "healthy"

    def test_health_check(self, client):
        """Test basic health check."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["version"] == "1.0.0"

    def test_detailed_health_check(self, client):
        """Test detailed health check."""
        response = client.get("/health/detailed")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "checks" in data
        assert "timestamp" in data


class TestToolsAPI:
    """Test the tools API endpoints."""

    def test_list_tools(self, client):
        """Test listing all available tools."""
        response = client.get("/api/v1/tools/")

        assert response.status_code == 200
        data = response.json()
        assert "tools" in data
        assert "timestamp" in data
        assert data["tools"]["total_tools"] == 5

    def test_get_tool_info(self, client):
        """Test getting information about a specific tool."""
        response = client.get("/api/v1/tools/get_directions")

        assert response.status_code == 200
        data = response.json()
        assert data["tool_name"] == "get_directions"
        assert "description" in data
        assert "schema" in data
        assert "timestamp" in data

    def test_get_nonexistent_tool_info(self, client):
        """Test getting info for a non-existent tool."""
        response = client.get("/api/v1/tools/nonexistent_tool")

        assert response.status_code == 404
        data = response.json()
        assert "Tool 'nonexistent_tool' not found" in data["detail"]

    @patch('tools.directions.google_maps_service')
    def test_execute_directions_tool(self, mock_service, client, sample_tool_parameters):
        """Test executing directions tool via API."""
        mock_service.get_directions = AsyncMock(return_value={
            "origin": {"address": "123 Test St", "latitude": 40.7128, "longitude": -74.0060},
            "destination": {"address": "456 Demo Ave", "latitude": 40.7589, "longitude": -73.9851},
            "routes": [{"distance_meters": 5000, "duration_seconds": 600, "polyline": "test", "summary": "test", "warnings": [], "steps": []}],
            "transport_mode": "driving"
        })

        response = client.post(
            "/api/v1/tools/directions",
            json=sample_tool_parameters["directions"]
        )

        assert response.status_code == 200
        data = response.json()
        assert "origin" in data
        assert "destination" in data
        assert "routes" in data

    def test_execute_tool_with_invalid_parameters(self, client):
        """Test executing tool with invalid parameters."""
        response = client.post(
            "/api/v1/tools/directions",
            json={
                "origin": "",  # Invalid empty origin
                "destination": "456 Demo Ave",
                "mode": "driving"
            }
        )

        assert response.status_code == 400

    def test_execute_tool_generic_endpoint(self, client, sample_tool_parameters):
        """Test generic tool execution endpoint."""
        with patch('tools.directions.google_maps_service') as mock_service:
            mock_service.get_directions = AsyncMock(return_value={
                "origin": {"address": "123 Test St", "latitude": 40.7128, "longitude": -74.0060},
                "destination": {"address": "456 Demo Ave", "latitude": 40.7589, "longitude": -73.9851},
                "routes": [{"distance_meters": 5000, "duration_seconds": 600, "polyline": "test", "summary": "test", "warnings": [], "steps": []}],
                "transport_mode": "driving"
            })

            response = client.post(
                "/api/v1/tools/execute",
                json={
                    "tool_name": "get_directions",
                    "parameters": sample_tool_parameters["directions"]
                }
            )

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "result" in data
            assert "execution_time_ms" in data

    def test_batch_tool_execution(self, client, sample_tool_parameters):
        """Test batch tool execution."""
        with patch('tools.directions.google_maps_service') as mock_maps, \
             patch('tools.places.google_places_service') as mock_places:

            mock_maps.get_directions = AsyncMock(return_value={
                "origin": {"address": "123 Test St", "latitude": 40.7128, "longitude": -74.0060},
                "destination": {"address": "456 Demo Ave", "latitude": 40.7589, "longitude": -73.9851},
                "routes": [{"distance_meters": 5000, "duration_seconds": 600, "polyline": "test", "summary": "test", "warnings": [], "steps": []}],
                "transport_mode": "driving"
            })

            mock_places.search_nearby_places = AsyncMock(return_value={
                "search_location": {"address": "123 Test St", "latitude": 40.7128, "longitude": -74.0060},
                "category": "restaurant",
                "radius_meters": 5000,
                "places": [],
                "total_results": 0
            })

            batch_request = [
                {
                    "tool_name": "get_directions",
                    "parameters": sample_tool_parameters["directions"]
                },
                {
                    "tool_name": "search_nearby_places",
                    "parameters": sample_tool_parameters["places"]
                }
            ]

            response = client.post("/api/v1/tools/batch", json=batch_request)

            assert response.status_code == 200
            data = response.json()
            assert "batch_results" in data
            assert data["total_tools"] == 2
            assert data["successful"] == 2
            assert data["failed"] == 0

    def test_batch_tool_execution_limit(self, client):
        """Test batch tool execution with too many tools."""
        # Create more than 10 tools
        batch_request = [
            {"tool_name": "get_directions", "parameters": {"origin": "A", "destination": "B"}}
            for _ in range(11)
        ]

        response = client.post("/api/v1/tools/batch", json=batch_request)

        assert response.status_code == 400
        assert "Maximum 10 tools per batch" in response.json()["detail"]


class TestChatAPI:
    """Test the chat API endpoints."""

    @patch('services.chat.chat_service')
    def test_create_chat_session(self, mock_service, client):
        """Test creating a new chat session."""
        mock_service.create_session = AsyncMock(return_value={
            "session_id": "test_session_123",
            "user_id": "test_user_456",
            "status": "active",
            "created_at": "2024-01-01T12:00:00Z"
        })

        response = client.post(
            "/api/v1/chat/sessions",
            params={
                "user_id": "test_user_456",
                "initial_location": "123 Test St, Test City"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "test_session_123"
        assert data["user_id"] == "test_user_456"
        assert data["status"] == "active"

    @patch('services.chat.chat_service')
    def test_get_session_history(self, mock_service, client):
        """Test getting session history."""
        mock_service.get_session_history = AsyncMock(return_value={
            "session_id": "test_session_123",
            "status": "active",
            "created_at": "2024-01-01T12:00:00Z",
            "last_activity": "2024-01-01T12:30:00Z",
            "message_count": 5,
            "tool_calls_count": 2,
            "messages": []
        })

        response = client.get("/api/v1/chat/sessions/test_session_123")

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "test_session_123"
        assert data["message_count"] == 5
        assert data["tool_calls_count"] == 2

    def test_get_nonexistent_session_history(self, client):
        """Test getting history for a non-existent session."""
        with patch('services.chat.chat_service') as mock_service:
            mock_service.get_session_history = AsyncMock(
                side_effect=Exception("Session not found")
            )

            response = client.get("/api/v1/chat/sessions/nonexistent_session")

            assert response.status_code == 500

    @patch('services.chat.chat_service')
    def test_send_message(self, mock_service, client, sample_chat_message):
        """Test sending a message to a session."""
        async def mock_process_message(*args, **kwargs):
            yield {
                "type": "message",
                "message_id": "msg_123",
                "content": "Test response",
                "tool_calls": [],
                "processing_time_ms": 150.5,
                "timestamp": "2024-01-01T12:30:00Z"
            }

        mock_service.process_message = mock_process_message

        response = client.post(
            f"/api/v1/chat/sessions/{sample_chat_message['session_id']}/messages",
            json={"message": sample_chat_message["message"]}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "message"
        assert data["content"] == "Test response"
        assert "processing_time_ms" in data

    @patch('services.chat.chat_service')
    def test_close_session(self, mock_service, client):
        """Test closing a chat session."""
        mock_service.close_session = AsyncMock(return_value={
            "session_id": "test_session_123",
            "status": "completed",
            "closed_at": "2024-01-01T13:00:00Z",
            "total_messages": 10,
            "total_tool_calls": 3
        })

        response = client.delete("/api/v1/chat/sessions/test_session_123")

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "test_session_123"
        assert data["status"] == "completed"
        assert data["total_messages"] == 10

    @patch('services.chat.chat_service')
    def test_get_session_summary(self, mock_service, client):
        """Test getting session summary."""
        mock_service.get_session_history = AsyncMock(return_value={
            "session_id": "test_session_123",
            "status": "active",
            "created_at": "2024-01-01T12:00:00Z",
            "last_activity": "2024-01-01T12:30:00Z",
            "message_count": 5,
            "tool_calls_count": 2
        })

        response = client.get("/api/v1/chat/sessions/test_session_123/summary")

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "test_session_123"
        assert data["total_messages"] == 5
        assert data["total_tool_calls"] == 2
        assert data["duration_minutes"] == 30.0


class TestWebSocketStats:
    """Test WebSocket statistics endpoints."""

    def test_connection_stats(self, client):
        """Test getting WebSocket connection statistics."""
        response = client.get("/api/v1/ws/connections/stats")

        assert response.status_code == 200
        data = response.json()
        assert "total_connections" in data
        assert "active_sessions" in data
        assert "timestamp" in data

    @patch('api.websocket.manager')
    def test_broadcast_to_session(self, mock_manager, client):
        """Test broadcasting to a session."""
        mock_manager.broadcast_to_session = AsyncMock(return_value=2)

        response = client.post(
            "/api/v1/ws/sessions/test_session_123/broadcast",
            json={"message": "Test broadcast", "type": "notification"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "test_session_123"
        assert data["connections_reached"] == 2