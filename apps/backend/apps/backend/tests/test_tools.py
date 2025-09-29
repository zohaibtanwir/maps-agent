"""
Tests for the tool system and individual tools.
"""

import pytest
from unittest.mock import patch, AsyncMock

from tools.registry import tool_registry
from tools.directions import get_directions
from tools.distance import calculate_distance
from tools.places import search_nearby_places
from core.exceptions import ToolExecutionError, ValidationError


class TestToolRegistry:
    """Test the tool registry functionality."""

    def test_get_tool_schemas(self):
        """Test getting tool schemas for Claude."""
        schemas = tool_registry.get_tool_schemas()

        assert len(schemas) == 5
        assert all("name" in schema for schema in schemas)
        assert all("description" in schema for schema in schemas)
        assert all("input_schema" in schema for schema in schemas)

    def test_get_tool_names(self):
        """Test getting list of tool names."""
        names = tool_registry.get_tool_names()

        expected_tools = [
            "get_directions",
            "calculate_distance",
            "find_departure_time",
            "search_nearby_places",
            "compare_transportation_costs"
        ]

        assert len(names) == 5
        for tool in expected_tools:
            assert tool in names

    def test_get_tool_info(self):
        """Test getting information about a specific tool."""
        info = tool_registry.get_tool_info("get_directions")

        assert info is not None
        assert "schema" in info
        assert "function" in info
        assert "description" in info
        assert info["description"] == "Get directions between locations with real-time traffic"

    def test_get_tool_info_nonexistent(self):
        """Test getting info for a non-existent tool."""
        info = tool_registry.get_tool_info("nonexistent_tool")
        assert info is None

    def test_validate_tool_parameters_valid(self):
        """Test parameter validation with valid parameters."""
        parameters = {
            "origin": "123 Test St",
            "destination": "456 Demo Ave",
            "mode": "driving"
        }

        result = tool_registry.validate_tool_parameters("get_directions", parameters)

        assert result["valid"] is True
        assert len(result["errors"]) == 0
        assert len(result["missing_required"]) == 0

    def test_validate_tool_parameters_missing_required(self):
        """Test parameter validation with missing required parameters."""
        parameters = {
            "origin": "123 Test St"
            # Missing required 'destination'
        }

        result = tool_registry.validate_tool_parameters("get_directions", parameters)

        assert result["valid"] is False
        assert "destination" in result["missing_required"]
        assert len(result["errors"]) > 0

    @pytest.mark.asyncio
    async def test_execute_tool_nonexistent(self):
        """Test executing a non-existent tool."""
        with pytest.raises(ToolExecutionError, match="Tool 'nonexistent_tool' not found"):
            await tool_registry.execute_tool("nonexistent_tool", {})


class TestDirectionsTool:
    """Test the get_directions tool."""

    @pytest.mark.asyncio
    @patch('tools.directions.google_maps_service')
    async def test_get_directions_success(self, mock_service, sample_tool_parameters):
        """Test successful directions request."""
        # Mock the service response
        mock_service.get_directions = AsyncMock(return_value={
            "origin": {"address": "123 Test St", "latitude": 40.7128, "longitude": -74.0060},
            "destination": {"address": "456 Demo Ave", "latitude": 40.7589, "longitude": -73.9851},
            "routes": [{
                "distance_meters": 5000,
                "duration_seconds": 600,
                "polyline": "test_polyline",
                "summary": "Test route",
                "warnings": [],
                "steps": []
            }],
            "transport_mode": "driving"
        })

        result = await get_directions(**sample_tool_parameters["directions"])

        assert result is not None
        assert "origin" in result
        assert "destination" in result
        assert "routes" in result
        assert "summary" in result
        assert len(result["routes"]) == 1

    @pytest.mark.asyncio
    async def test_get_directions_validation_error(self):
        """Test directions with invalid parameters."""
        with pytest.raises(ToolExecutionError):
            await get_directions(origin="", destination="456 Demo Ave", mode="driving")

    @pytest.mark.asyncio
    async def test_get_directions_invalid_mode(self):
        """Test directions with invalid transportation mode."""
        with pytest.raises(ToolExecutionError):
            await get_directions(
                origin="123 Test St",
                destination="456 Demo Ave",
                mode="teleporting"
            )


class TestDistanceTool:
    """Test the calculate_distance tool."""

    @pytest.mark.asyncio
    @patch('tools.distance.google_maps_service')
    async def test_calculate_distance_success(self, mock_service, sample_tool_parameters):
        """Test successful distance calculation."""
        mock_service.calculate_distance_matrix = AsyncMock(return_value={
            "transport_mode": "driving",
            "results": [[{
                "origin": "123 Test St",
                "destination": "456 Demo Ave",
                "distance_meters": 5000,
                "duration_seconds": 600,
                "status": "OK"
            }]]
        })

        result = await calculate_distance(**sample_tool_parameters["distance"])

        assert result is not None
        assert result["calculation_type"] == "single"
        assert result["status"] == "success"
        assert "distance" in result
        assert "duration" in result
        assert result["distance"]["meters"] == 5000

    @pytest.mark.asyncio
    async def test_calculate_distance_multiple_origins(self, sample_tool_parameters):
        """Test distance calculation with multiple origins."""
        params = sample_tool_parameters["distance"].copy()
        params["multiple_origins"] = ["789 Third St", "101 Fourth Ave"]

        with patch('tools.distance.google_maps_service') as mock_service:
            mock_service.calculate_distance_matrix = AsyncMock(return_value={
                "transport_mode": "driving",
                "results": [
                    [{"origin": "123 Test St", "destination": "456 Demo Ave", "distance_meters": 5000, "duration_seconds": 600, "status": "OK"}],
                    [{"origin": "789 Third St", "destination": "456 Demo Ave", "distance_meters": 7000, "duration_seconds": 800, "status": "OK"}],
                    [{"origin": "101 Fourth Ave", "destination": "456 Demo Ave", "distance_meters": 3000, "duration_seconds": 400, "status": "OK"}]
                ]
            })

            result = await calculate_distance(**params)

            assert result["calculation_type"] == "matrix"
            assert len(result["matrix"]) == 3
            assert "analysis" in result


class TestPlacesTool:
    """Test the search_nearby_places tool."""

    @pytest.mark.asyncio
    @patch('tools.places.google_places_service')
    async def test_search_places_success(self, mock_service, sample_tool_parameters):
        """Test successful places search."""
        mock_service.search_nearby_places = AsyncMock(return_value={
            "search_location": {"address": "123 Test St", "latitude": 40.7128, "longitude": -74.0060},
            "category": "restaurant",
            "radius_meters": 5000,
            "places": [{
                "place_id": "test_place_1",
                "name": "Test Restaurant",
                "address": "789 Food St",
                "latitude": 40.7138,
                "longitude": -74.0070,
                "rating": 4.5,
                "user_ratings_total": 123,
                "price_level": 2,
                "types": ["restaurant"],
                "photos": [],
                "distance_meters": 500
            }],
            "total_results": 1
        })

        result = await search_nearby_places(**sample_tool_parameters["places"])

        assert result is not None
        assert "search_location" in result
        assert "places" in result
        assert "search_summary" in result
        assert len(result["places"]) == 1
        assert result["search_summary"]["total_found"] == 1

    @pytest.mark.asyncio
    async def test_search_places_validation_error(self):
        """Test places search with invalid parameters."""
        with pytest.raises(ToolExecutionError):
            await search_nearby_places(
                location="",
                category="restaurant"
            )

    @pytest.mark.asyncio
    async def test_search_places_invalid_radius(self):
        """Test places search with invalid radius."""
        with pytest.raises(ToolExecutionError):
            await search_nearby_places(
                location="123 Test St",
                category="restaurant",
                radius=100000  # Too large
            )


class TestToolIntegration:
    """Test tool integration with registry."""

    @pytest.mark.asyncio
    @patch('tools.directions.google_maps_service')
    async def test_registry_execute_directions(self, mock_service, sample_tool_parameters):
        """Test executing directions through registry."""
        mock_service.get_directions = AsyncMock(return_value={
            "origin": {"address": "123 Test St", "latitude": 40.7128, "longitude": -74.0060},
            "destination": {"address": "456 Demo Ave", "latitude": 40.7589, "longitude": -73.9851},
            "routes": [{"distance_meters": 5000, "duration_seconds": 600, "polyline": "test", "summary": "test", "warnings": [], "steps": []}],
            "transport_mode": "driving"
        })

        result = await tool_registry.execute_tool("get_directions", sample_tool_parameters["directions"])

        assert result["success"] is True
        assert "result" in result
        assert "execution_time_ms" in result
        assert result["tool_name"] == "get_directions"

    @pytest.mark.asyncio
    async def test_registry_execute_multiple_tools(self, sample_tool_parameters):
        """Test executing multiple tools through registry."""
        tool_calls = [
            {"name": "get_directions", "input": sample_tool_parameters["directions"], "id": "call_1"},
            {"name": "search_nearby_places", "input": sample_tool_parameters["places"], "id": "call_2"}
        ]

        with patch('tools.directions.google_maps_service') as mock_maps, \
             patch('tools.places.google_places_service') as mock_places:

            # Setup mocks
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

            results = await tool_registry.execute_multiple_tools(tool_calls)

            assert len(results) == 2
            assert all(result["success"] for result in results)
            assert results[0]["tool_call_id"] == "call_1"
            assert results[1]["tool_call_id"] == "call_2"