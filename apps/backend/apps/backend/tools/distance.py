"""
Calculate distance tool for the Maps Chatbot.
Provides distance and time calculations with multiple transport modes.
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
CALCULATE_DISTANCE_TOOL: ToolParam = {
    "name": "calculate_distance",
    "description": "Calculate distance and travel time between locations with support for multiple origins and destinations",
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
            "multiple_origins": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Multiple origin locations for distance matrix calculation"
            },
            "multiple_destinations": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Multiple destination locations for distance matrix calculation"
            }
        },
        "required": ["origin", "destination"]
    }
}


async def calculate_distance(
    origin: str,
    destination: str,
    mode: str = "driving",
    departure_time: Optional[str] = None,
    multiple_origins: Optional[List[str]] = None,
    multiple_destinations: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Calculate distance and travel time between locations.

    Args:
        origin: Primary origin location
        destination: Primary destination location
        mode: Transportation mode (driving, walking, transit, cycling)
        departure_time: Departure time in ISO format
        multiple_origins: Additional origin locations for matrix calculation
        multiple_destinations: Additional destination locations for matrix calculation

    Returns:
        Distance calculation results with travel times and distances

    Raises:
        ToolExecutionError: If the tool execution fails
    """
    start_time = time.time()
    tool_name = "calculate_distance"

    try:
        logger.info(
            "Executing calculate_distance tool",
            origin=origin,
            destination=destination,
            mode=mode,
            has_multiple_origins=bool(multiple_origins),
            has_multiple_destinations=bool(multiple_destinations)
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

        # Determine if this is a matrix calculation or single point-to-point
        if multiple_origins or multiple_destinations:
            # Matrix calculation
            origins = [origin]
            if multiple_origins:
                origins.extend(multiple_origins)

            destinations = [destination]
            if multiple_destinations:
                destinations.extend(multiple_destinations)

            result = await google_maps_service.calculate_distance_matrix(
                origins=origins,
                destinations=destinations,
                mode=mode,
                departure_time=parsed_departure_time
            )

            enhanced_result = _enhance_matrix_result(result, mode)

        else:
            # Single point-to-point calculation
            result = await google_maps_service.calculate_distance_matrix(
                origins=[origin],
                destinations=[destination],
                mode=mode,
                departure_time=parsed_departure_time
            )

            enhanced_result = _enhance_single_result(result, mode, origin, destination)

        duration = time.time() - start_time
        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=True,
            mode=mode,
            is_matrix=bool(multiple_origins or multiple_destinations)
        )

        logger.info(
            "calculate_distance tool completed successfully",
            duration_ms=round(duration * 1000, 2),
            calculation_type="matrix" if multiple_origins or multiple_destinations else "single"
        )

        return enhanced_result

    except ValidationError as e:
        duration = time.time() - start_time
        error_msg = f"Validation error in calculate_distance: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("calculate_distance validation error", error=str(e))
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
        error_msg = f"Error in calculate_distance: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("calculate_distance tool error", error=str(e))
        raise ToolExecutionError(
            message=error_msg,
            tool_name=tool_name,
            tool_parameters={
                "origin": origin,
                "destination": destination,
                "mode": mode
            }
        )


def _enhance_single_result(result: Dict[str, Any], mode: str, origin: str, destination: str) -> Dict[str, Any]:
    """
    Enhance single point-to-point distance calculation result.

    Args:
        result: Raw distance matrix result
        mode: Transportation mode
        origin: Origin location
        destination: Destination location

    Returns:
        Enhanced single calculation result
    """
    if not result["results"] or not result["results"][0] or not result["results"][0][0]:
        return {
            "calculation_type": "single",
            "origin": origin,
            "destination": destination,
            "transportation_mode": mode,
            "status": "failed",
            "error": "No route found between locations"
        }

    distance_info = result["results"][0][0]

    if distance_info["status"] != "OK":
        return {
            "calculation_type": "single",
            "origin": origin,
            "destination": destination,
            "transportation_mode": mode,
            "status": "failed",
            "error": f"Route calculation failed: {distance_info['status']}"
        }

    # Extract basic information
    distance_meters = distance_info["distance_meters"]
    duration_seconds = distance_info["duration_seconds"]
    traffic_duration = distance_info.get("duration_in_traffic_seconds")

    # Format readable values
    distance_text = _format_distance(distance_meters)
    duration_text = _format_duration(duration_seconds)

    enhanced = {
        "calculation_type": "single",
        "origin": origin,
        "destination": destination,
        "transportation_mode": mode,
        "status": "success",
        "distance": {
            "meters": distance_meters,
            "text": distance_text
        },
        "duration": {
            "seconds": duration_seconds,
            "text": duration_text
        }
    }

    # Add traffic information if available
    if traffic_duration and traffic_duration != duration_seconds:
        delay_seconds = traffic_duration - duration_seconds
        enhanced["traffic_info"] = {
            "duration_with_traffic_seconds": traffic_duration,
            "duration_with_traffic_text": _format_duration(traffic_duration),
            "delay_seconds": delay_seconds,
            "delay_text": _format_duration(delay_seconds)
        }

    # Add mode-specific insights
    enhanced["insights"] = _get_distance_insights(mode, distance_meters, duration_seconds)

    return enhanced


def _enhance_matrix_result(result: Dict[str, Any], mode: str) -> Dict[str, Any]:
    """
    Enhance distance matrix calculation result.

    Args:
        result: Raw distance matrix result
        mode: Transportation mode

    Returns:
        Enhanced matrix calculation result
    """
    enhanced = {
        "calculation_type": "matrix",
        "transportation_mode": mode,
        "status": "success",
        "matrix": []
    }

    total_successful = 0
    total_failed = 0

    for row_idx, row in enumerate(result["results"]):
        row_results = []

        for col_idx, distance_info in enumerate(row):
            if distance_info["status"] == "OK":
                distance_meters = distance_info["distance_meters"]
                duration_seconds = distance_info["duration_seconds"]
                traffic_duration = distance_info.get("duration_in_traffic_seconds")

                route_result = {
                    "origin": distance_info["origin"],
                    "destination": distance_info["destination"],
                    "status": "success",
                    "distance": {
                        "meters": distance_meters,
                        "text": _format_distance(distance_meters)
                    },
                    "duration": {
                        "seconds": duration_seconds,
                        "text": _format_duration(duration_seconds)
                    }
                }

                # Add traffic info if available
                if traffic_duration and traffic_duration != duration_seconds:
                    route_result["traffic_info"] = {
                        "duration_with_traffic_seconds": traffic_duration,
                        "duration_with_traffic_text": _format_duration(traffic_duration),
                        "delay_seconds": traffic_duration - duration_seconds
                    }

                total_successful += 1
            else:
                route_result = {
                    "origin": distance_info["origin"],
                    "destination": distance_info["destination"],
                    "status": "failed",
                    "error": distance_info["status"]
                }
                total_failed += 1

            row_results.append(route_result)

        enhanced["matrix"].append(row_results)

    # Add summary statistics
    enhanced["summary"] = {
        "total_calculations": total_successful + total_failed,
        "successful_calculations": total_successful,
        "failed_calculations": total_failed,
        "success_rate": total_successful / (total_successful + total_failed) if (total_successful + total_failed) > 0 else 0
    }

    # Add best/worst routes if there are multiple successful calculations
    if total_successful > 1:
        enhanced["analysis"] = _analyze_matrix_results(enhanced["matrix"])

    return enhanced


def _analyze_matrix_results(matrix: List[List[Dict]]) -> Dict[str, Any]:
    """Analyze matrix results to find best/worst routes."""
    successful_routes = []

    for row in matrix:
        for route in row:
            if route["status"] == "success":
                successful_routes.append(route)

    if not successful_routes:
        return {}

    # Find shortest distance
    shortest_route = min(successful_routes, key=lambda x: x["distance"]["meters"])

    # Find fastest route
    fastest_route = min(successful_routes, key=lambda x: x["duration"]["seconds"])

    # Find longest distance
    longest_route = max(successful_routes, key=lambda x: x["distance"]["meters"])

    # Find slowest route
    slowest_route = max(successful_routes, key=lambda x: x["duration"]["seconds"])

    return {
        "shortest_distance": {
            "origin": shortest_route["origin"],
            "destination": shortest_route["destination"],
            "distance": shortest_route["distance"]["text"],
            "duration": shortest_route["duration"]["text"]
        },
        "fastest_route": {
            "origin": fastest_route["origin"],
            "destination": fastest_route["destination"],
            "distance": fastest_route["distance"]["text"],
            "duration": fastest_route["duration"]["text"]
        },
        "longest_distance": {
            "origin": longest_route["origin"],
            "destination": longest_route["destination"],
            "distance": longest_route["distance"]["text"],
            "duration": longest_route["duration"]["text"]
        },
        "slowest_route": {
            "origin": slowest_route["origin"],
            "destination": slowest_route["destination"],
            "distance": slowest_route["distance"]["text"],
            "duration": slowest_route["duration"]["text"]
        }
    }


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


def _get_distance_insights(mode: str, distance_meters: int, duration_seconds: int) -> List[str]:
    """Generate insights based on distance and transportation mode."""
    insights = []
    distance_km = distance_meters / 1000
    duration_minutes = duration_seconds / 60

    if mode == "driving":
        # Calculate average speed
        if duration_seconds > 0:
            avg_speed_kmh = (distance_km / (duration_seconds / 3600))
            if avg_speed_kmh < 20:
                insights.append("Heavy traffic or urban driving conditions indicated by low average speed")
            elif avg_speed_kmh > 80:
                insights.append("Highway driving likely with good traffic conditions")

        if distance_km > 100:
            insights.append("Long distance drive - consider rest stops and fuel needs")

    elif mode == "walking":
        if distance_km > 5:
            insights.append("This is a significant walk - consider if all parties are comfortable with the distance")

        if duration_minutes > 60:
            insights.append("Over 1 hour of walking - bring water and consider weather conditions")

        # Walking speed analysis
        if duration_seconds > 0:
            avg_speed_kmh = (distance_km / (duration_seconds / 3600))
            if avg_speed_kmh < 3:
                insights.append("Slower walking pace expected due to terrain or area characteristics")

    elif mode == "cycling":
        if distance_km > 20:
            insights.append("Longer bike ride - ensure bike is in good condition and bring supplies")

        if duration_seconds > 0:
            avg_speed_kmh = (distance_km / (duration_seconds / 3600))
            if avg_speed_kmh > 25:
                insights.append("Fast cycling route - likely includes downhill or bike-friendly paths")

    elif mode == "transit":
        insights.append("Public transit time includes walking to/from stops and potential waiting")

        if duration_minutes > 60:
            insights.append("Long transit journey - check schedules and consider alternative departure times")

    return insights