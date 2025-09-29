"""
REST API endpoints for tools functionality.
Provides direct access to tools for testing and integration.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from core.logging import get_logger
from core.exceptions import ToolExecutionError, ValidationError
from models.requests import (
    DirectionsRequest, DistanceRequest, DepartureTimeRequest,
    PlacesSearchRequest, TransportationCostRequest
)
from models.responses import (
    DirectionsResponse, DistanceResponse, DepartureTimeResponse,
    PlacesSearchResponse, TransportationCostResponse, ToolResult
)
from tools.registry import tool_registry


logger = get_logger(__name__)

router = APIRouter()


class ToolExecutionRequest(BaseModel):
    """Generic tool execution request."""
    tool_name: str
    parameters: Dict[str, Any]


@router.get("/", response_model=Dict[str, Any])
async def list_tools():
    """
    List all available tools.

    Returns:
        Information about all available tools
    """
    registry_info = tool_registry.get_registry_info()
    return {
        "tools": registry_info,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/{tool_name}")
async def get_tool_info(tool_name: str):
    """
    Get information about a specific tool.

    Args:
        tool_name: Name of the tool

    Returns:
        Tool information including schema and description
    """
    tool_info = tool_registry.get_tool_info(tool_name)

    if not tool_info:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found")

    return {
        "tool_name": tool_name,
        "description": tool_info["description"],
        "schema": tool_info["schema"],
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/execute")
async def execute_tool(request: ToolExecutionRequest):
    """
    Execute a tool with given parameters.

    Args:
        request: Tool execution request

    Returns:
        Tool execution result
    """
    try:
        # Validate tool parameters
        validation = tool_registry.validate_tool_parameters(
            request.tool_name,
            request.parameters
        )

        if not validation["valid"]:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Parameter validation failed",
                    "validation_errors": validation["errors"]
                }
            )

        # Execute tool
        result = await tool_registry.execute_tool(
            request.tool_name,
            request.parameters
        )

        return result

    except ToolExecutionError as e:
        logger.error("Tool execution failed", tool_name=request.tool_name, error=str(e))
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("Unexpected error executing tool", tool_name=request.tool_name, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


# Specific tool endpoints for easier testing and integration

@router.post("/directions")
async def get_directions(request: DirectionsRequest):
    """Get directions between two locations."""
    try:
        result = await tool_registry.execute_tool("get_directions", request.dict())
        return result["result"]

    except ToolExecutionError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("Error in directions endpoint", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/distance")
async def calculate_distance(request: DistanceRequest):
    """Calculate distance and travel time between locations."""
    try:
        result = await tool_registry.execute_tool("calculate_distance", request.dict())
        return result["result"]

    except ToolExecutionError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("Error in distance endpoint", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/departure-time")
async def find_departure_time(request: DepartureTimeRequest):
    """Calculate optimal departure time to arrive by specific time."""
    try:
        result = await tool_registry.execute_tool("find_departure_time", request.dict())
        return result["result"]

    except ToolExecutionError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("Error in departure time endpoint", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/places")
async def search_places(request: PlacesSearchRequest):
    """Search for places near a location."""
    try:
        result = await tool_registry.execute_tool("search_nearby_places", request.dict())
        return result["result"]

    except ToolExecutionError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("Error in places search endpoint", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/transportation-costs")
async def compare_costs(request: TransportationCostRequest):
    """Compare transportation costs across different methods."""
    try:
        result = await tool_registry.execute_tool("compare_transportation_costs", request.dict())
        return result["result"]

    except ToolExecutionError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("Error in transportation costs endpoint", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/batch")
async def execute_batch_tools(tools: List[ToolExecutionRequest]):
    """
    Execute multiple tools in batch.

    Args:
        tools: List of tool execution requests

    Returns:
        List of tool execution results
    """
    try:
        # Limit batch size
        if len(tools) > 10:
            raise HTTPException(status_code=400, detail="Maximum 10 tools per batch")

        results = []

        for tool_request in tools:
            try:
                # Validate parameters
                validation = tool_registry.validate_tool_parameters(
                    tool_request.tool_name,
                    tool_request.parameters
                )

                if not validation["valid"]:
                    results.append({
                        "tool_name": tool_request.tool_name,
                        "success": False,
                        "error": "Parameter validation failed",
                        "validation_errors": validation["errors"]
                    })
                    continue

                # Execute tool
                result = await tool_registry.execute_tool(
                    tool_request.tool_name,
                    tool_request.parameters
                )

                results.append({
                    "tool_name": tool_request.tool_name,
                    "success": True,
                    "result": result["result"],
                    "execution_time_ms": result["execution_time_ms"]
                })

            except ToolExecutionError as e:
                logger.error("Tool execution failed in batch", tool_name=tool_request.tool_name, error=str(e))
                results.append({
                    "tool_name": tool_request.tool_name,
                    "success": False,
                    "error": str(e)
                })

            except Exception as e:
                logger.error("Unexpected error in batch execution", tool_name=tool_request.tool_name, error=str(e))
                results.append({
                    "tool_name": tool_request.tool_name,
                    "success": False,
                    "error": "Internal server error"
                })

        return {
            "batch_results": results,
            "total_tools": len(tools),
            "successful": len([r for r in results if r["success"]]),
            "failed": len([r for r in results if not r["success"]]),
            "timestamp": datetime.utcnow().isoformat()
        }

    except HTTPException:
        raise

    except Exception as e:
        logger.error("Unexpected error in batch tool execution", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")