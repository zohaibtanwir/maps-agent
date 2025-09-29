"""
Get directions tool for the Maps Chatbot.
Provides multi-modal routing with real-time traffic information.
"""

import time
from datetime import datetime
from typing import Dict, Any, Optional, List

from anthropic.types import ToolParam

from core.logging import get_logger, log_tool_execution
from core.exceptions import ToolExecutionError, ValidationError
from services.maps import google_maps_service


logger = get_logger(__name__)


# Tool schema for Claude function calling
GET_DIRECTIONS_TOOL: ToolParam = {
    "name": "get_directions",
    "description": "Get directions between two locations with support for multiple transportation modes and real-time traffic",
    "input_schema": {
        "type": "object",
        "properties": {
            "origin": {
                "type": "string",
                "description": "Starting location (address, place name, or coordinates)"
            },
            "destination": {
                "type": "string",
                "description": "Destination location (address, place name, or coordinates)"
            },
            "mode": {
                "type": "string",
                "enum": ["driving", "walking", "transit", "cycling"],
                "description": "Transportation mode",
                "default": "driving"
            },
            "departure_time": {
                "type": "string",
                "description": "Departure time in ISO format (optional, for traffic calculation)"
            },
            "alternatives": {
                "type": "boolean",
                "description": "Include alternative routes",
                "default": False
            },
            "avoid": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["tolls", "highways", "ferries"]
                },
                "description": "Features to avoid in routing"
            }
        },
        "required": ["origin", "destination"]
    }
}


async def get_directions(
    origin: str,
    destination: str,
    mode: str = "driving",
    departure_time: Optional[str] = None,
    alternatives: bool = False,
    avoid: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Get directions between two locations.

    Args:
        origin: Starting location
        destination: Destination location
        mode: Transportation mode (driving, walking, transit, cycling)
        departure_time: Departure time in ISO format
        alternatives: Whether to include alternative routes
        avoid: Features to avoid (tolls, highways, ferries)

    Returns:
        Directions response with routes and turn-by-turn instructions

    Raises:
        ToolExecutionError: If the tool execution fails
    """
    start_time = time.time()
    tool_name = "get_directions"

    try:
        logger.info(
            "Executing get_directions tool",
            origin=origin,
            destination=destination,
            mode=mode,
            alternatives=alternatives
        )

        # Validate inputs
        if not origin.strip() or not destination.strip():
            raise ValidationError("Origin and destination cannot be empty")

        # Parse departure time if provided
        parsed_departure_time = None
        if departure_time:
            try:
                parsed_departure_time = datetime.fromisoformat(departure_time.replace('Z', '+00:00'))
            except ValueError as e:
                logger.warning("Invalid departure time format", departure_time=departure_time, error=str(e))
                # Continue without departure time rather than failing

        # Call Google Maps service
        result = await google_maps_service.get_directions(
            origin=origin,
            destination=destination,
            mode=mode,
            departure_time=parsed_departure_time,
            alternatives=alternatives,
            avoid=avoid or []
        )

        # Enhance the result with additional information
        enhanced_result = _enhance_directions_result(result, mode)

        duration = time.time() - start_time
        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=True,
            origin=origin,
            destination=destination,
            mode=mode,
            num_routes=len(enhanced_result["routes"])
        )

        logger.info(
            "get_directions tool completed successfully",
            duration_ms=round(duration * 1000, 2),
            num_routes=len(enhanced_result["routes"])
        )

        return enhanced_result

    except ValidationError as e:
        duration = time.time() - start_time
        error_msg = f"Validation error in get_directions: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("get_directions validation error", error=str(e))
        raise ToolExecutionError(
            message=error_msg,
            tool_name=tool_name,
            tool_parameters={
                "origin": origin,
                "destination": destination,
                "mode": mode
            }
        )

    except Exception as e:
        duration = time.time() - start_time
        error_msg = f"Error in get_directions: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("get_directions tool error", error=str(e))
        raise ToolExecutionError(
            message=error_msg,
            tool_name=tool_name,
            tool_parameters={
                "origin": origin,
                "destination": destination,
                "mode": mode
            }
        )


def _enhance_directions_result(result: Dict[str, Any], mode: str) -> Dict[str, Any]:
    """
    Enhance directions result with additional information and formatting.

    Args:
        result: Raw directions result from Google Maps
        mode: Transportation mode

    Returns:
        Enhanced result with additional information
    """
    enhanced = result.copy()

    # Add summary information
    if enhanced["routes"]:
        primary_route = enhanced["routes"][0]

        # Format duration text
        duration_seconds = primary_route["duration_seconds"]
        duration_text = _format_duration(duration_seconds)

        # Format distance text
        distance_meters = primary_route["distance_meters"]
        distance_text = _format_distance(distance_meters)

        # Add traffic information if available
        traffic_duration = primary_route.get("duration_in_traffic_seconds")
        traffic_info = None
        if traffic_duration and traffic_duration != duration_seconds:
            delay_seconds = traffic_duration - duration_seconds
            if delay_seconds > 60:  # Only show if delay is significant
                traffic_info = {
                    "duration_with_traffic_seconds": traffic_duration,
                    "delay_seconds": delay_seconds,
                    "delay_text": _format_duration(delay_seconds)
                }

        enhanced["summary"] = {
            "total_distance": distance_text,
            "total_duration": duration_text,
            "transportation_mode": mode,
            "traffic_info": traffic_info,
            "route_warnings": primary_route.get("warnings", [])
        }

        # Add mode-specific tips
        enhanced["travel_tips"] = _get_travel_tips(mode, primary_route)

    return enhanced


def _format_duration(seconds: int) -> str:
    """Format duration in seconds to human-readable text."""
    if seconds < 60:
        return f"{seconds} seconds"
    elif seconds < 3600:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        if remaining_seconds > 0:
            return f"{minutes} minutes {remaining_seconds} seconds"
        return f"{minutes} minutes"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        if minutes > 0:
            return f"{hours} hours {minutes} minutes"
        return f"{hours} hours"


def _format_distance(meters: int) -> str:
    """Format distance in meters to human-readable text."""
    if meters < 1000:
        return f"{meters} meters"
    else:
        kilometers = meters / 1000
        if kilometers < 10:
            return f"{kilometers:.1f} km"
        else:
            return f"{kilometers:.0f} km"


def _get_travel_tips(mode: str, route: Dict[str, Any]) -> List[str]:
    """Generate travel tips based on transportation mode and route."""
    tips = []

    if mode == "driving":
        distance_km = route["distance_meters"] / 1000

        if route.get("duration_in_traffic_seconds"):
            tips.append("Traffic conditions have been factored into the estimated travel time")

        if distance_km > 50:
            tips.append("Consider checking fuel levels for this longer journey")

        if route.get("warnings"):
            tips.append("Check route warnings for potential issues")

    elif mode == "walking":
        distance_km = route["distance_meters"] / 1000

        if distance_km > 2:
            tips.append("This is a longer walk - consider bringing water")

        if route["duration_seconds"] > 1800:  # 30 minutes
            tips.append("Allow extra time for rest breaks on this walk")

    elif mode == "transit":
        tips.append("Check public transit schedules for any service disruptions")
        tips.append("Consider purchasing tickets or passes in advance")

    elif mode == "cycling":
        distance_km = route["distance_meters"] / 1000

        if distance_km > 10:
            tips.append("This is a longer bike ride - bring water and check your bike")

        tips.append("Check weather conditions and wear appropriate safety gear")

    return tips