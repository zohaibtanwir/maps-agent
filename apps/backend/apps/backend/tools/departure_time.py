"""
Find departure time tool for the Maps Chatbot.
Calculates optimal departure times to arrive by a specific time.
"""

import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from anthropic.types import ToolParam

from core.logging import get_logger, log_tool_execution
from core.exceptions import ToolExecutionError, ValidationError
from services.maps import google_maps_service


logger = get_logger(__name__)


# Tool schema for Claude function calling
FIND_DEPARTURE_TIME_TOOL: ToolParam = {
    "name": "find_departure_time",
    "description": "Calculate when to leave to arrive by a specific time, considering traffic and transportation mode",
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
            "arrival_time": {
                "type": "string",
                "description": "Desired arrival time in ISO format"
            },
            "mode": {
                "type": "string",
                "enum": ["driving", "walking", "transit", "cycling"],
                "description": "Transportation mode",
                "default": "driving"
            },
            "buffer_minutes": {
                "type": "integer",
                "description": "Buffer time in minutes to add before recommended departure",
                "default": 10,
                "minimum": 0,
                "maximum": 60
            }
        },
        "required": ["origin", "destination", "arrival_time"]
    }
}


async def find_departure_time(
    origin: str,
    destination: str,
    arrival_time: str,
    mode: str = "driving",
    buffer_minutes: int = 10
) -> Dict[str, Any]:
    """
    Calculate optimal departure time to arrive by a specific time.

    Args:
        origin: Starting location
        destination: Destination location
        arrival_time: Desired arrival time in ISO format
        mode: Transportation mode (driving, walking, transit, cycling)
        buffer_minutes: Buffer time in minutes to add

    Returns:
        Departure time calculation with recommendations

    Raises:
        ToolExecutionError: If the tool execution fails
    """
    start_time = time.time()
    tool_name = "find_departure_time"

    try:
        logger.info(
            "Executing find_departure_time tool",
            origin=origin,
            destination=destination,
            arrival_time=arrival_time,
            mode=mode,
            buffer_minutes=buffer_minutes
        )

        # Validate inputs
        if not origin.strip() or not destination.strip():
            raise ValidationError("Origin and destination cannot be empty")

        # Parse arrival time
        try:
            parsed_arrival_time = datetime.fromisoformat(arrival_time.replace('Z', '+00:00'))
        except ValueError as e:
            raise ValidationError(f"Invalid arrival time format: {str(e)}")

        # Validate arrival time is in the future
        current_time = datetime.now(parsed_arrival_time.tzinfo)
        if parsed_arrival_time <= current_time:
            raise ValidationError("Arrival time must be in the future")

        # Calculate departure time using iterative approach
        result = await _calculate_optimal_departure_time(
            origin=origin,
            destination=destination,
            arrival_time=parsed_arrival_time,
            mode=mode,
            buffer_minutes=buffer_minutes
        )

        duration = time.time() - start_time
        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=True,
            mode=mode,
            buffer_minutes=buffer_minutes
        )

        logger.info(
            "find_departure_time tool completed successfully",
            duration_ms=round(duration * 1000, 2),
            recommended_departure=result["recommended_departure_time"]
        )

        return result

    except ValidationError as e:
        duration = time.time() - start_time
        error_msg = f"Validation error in find_departure_time: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("find_departure_time validation error", error=str(e))
        raise ToolExecutionError(
            message=error_msg,
            tool_name=tool_name,
            tool_parameters={
                "origin": origin,
                "destination": destination,
                "arrival_time": arrival_time,
                "mode": mode
            }
        )

    except Exception as e:
        duration = time.time() - start_time
        error_msg = f"Error in find_departure_time: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("find_departure_time tool error", error=str(e))
        raise ToolExecutionError(
            message=error_msg,
            tool_name=tool_name,
            tool_parameters={
                "origin": origin,
                "destination": destination,
                "arrival_time": arrival_time,
                "mode": mode
            }
        )


async def _calculate_optimal_departure_time(
    origin: str,
    destination: str,
    arrival_time: datetime,
    mode: str,
    buffer_minutes: int
) -> Dict[str, Any]:
    """
    Calculate optimal departure time using iterative refinement.

    This function works backwards from the arrival time to find the best departure time,
    considering traffic patterns and transportation mode characteristics.
    """
    logger.info("Starting departure time calculation")

    # For non-driving modes, we'll use a simpler calculation since traffic isn't a factor
    if mode in ["walking", "cycling"]:
        return await _calculate_simple_departure_time(origin, destination, arrival_time, mode, buffer_minutes)

    # For driving and transit, we need to consider variable travel times
    return await _calculate_traffic_aware_departure_time(origin, destination, arrival_time, mode, buffer_minutes)


async def _calculate_simple_departure_time(
    origin: str,
    destination: str,
    arrival_time: datetime,
    mode: str,
    buffer_minutes: int
) -> Dict[str, Any]:
    """Calculate departure time for walking/cycling modes."""

    # Get current travel time estimate
    distance_result = await google_maps_service.calculate_distance_matrix(
        origins=[origin],
        destinations=[destination],
        mode=mode
    )

    if not distance_result["results"] or not distance_result["results"][0] or distance_result["results"][0][0]["status"] != "OK":
        raise ValidationError("Could not calculate travel time between locations")

    travel_info = distance_result["results"][0][0]
    travel_duration_seconds = travel_info["duration_seconds"]
    distance_meters = travel_info["distance_meters"]

    # Add buffer time
    total_duration_seconds = travel_duration_seconds + (buffer_minutes * 60)

    # Calculate departure time
    recommended_departure = arrival_time - timedelta(seconds=total_duration_seconds)

    # Geocode locations for response
    try:
        origin_info = await google_maps_service.geocode_location(origin)
        destination_info = await google_maps_service.geocode_location(destination)
    except Exception as e:
        logger.warning("Could not geocode locations", error=str(e))
        origin_info = {"address": origin, "latitude": None, "longitude": None}
        destination_info = {"address": destination, "latitude": None, "longitude": None}

    return {
        "origin": origin_info,
        "destination": destination_info,
        "arrival_time": arrival_time.isoformat(),
        "recommended_departure_time": recommended_departure.isoformat(),
        "travel_duration_seconds": travel_duration_seconds,
        "buffer_minutes": buffer_minutes,
        "total_duration_seconds": total_duration_seconds,
        "transport_mode": mode,
        "distance_meters": distance_meters,
        "confidence": "high",  # High confidence for walking/cycling as traffic isn't a factor
        "recommendations": _get_departure_recommendations(mode, travel_duration_seconds, buffer_minutes),
        "summary": {
            "departure_time_text": _format_time(recommended_departure),
            "arrival_time_text": _format_time(arrival_time),
            "travel_duration_text": _format_duration(travel_duration_seconds),
            "total_duration_text": _format_duration(total_duration_seconds),
            "distance_text": _format_distance(distance_meters)
        }
    }


async def _calculate_traffic_aware_departure_time(
    origin: str,
    destination: str,
    arrival_time: datetime,
    mode: str,
    buffer_minutes: int
) -> Dict[str, Any]:
    """Calculate departure time considering traffic patterns."""

    # Start with an initial estimate - work backwards from arrival time
    # We'll estimate initial travel time and then refine

    # Get base travel time (current conditions)
    base_result = await google_maps_service.calculate_distance_matrix(
        origins=[origin],
        destinations=[destination],
        mode=mode
    )

    if not base_result["results"] or not base_result["results"][0] or base_result["results"][0][0]["status"] != "OK":
        raise ValidationError("Could not calculate travel time between locations")

    base_travel_info = base_result["results"][0][0]
    base_duration_seconds = base_travel_info["duration_seconds"]
    distance_meters = base_travel_info["distance_meters"]

    # For driving, try to get traffic-aware estimate for the arrival time
    if mode == "driving":
        # Calculate a departure time that accounts for potential traffic
        # We'll sample a few departure times around our estimate

        estimated_departure = arrival_time - timedelta(seconds=base_duration_seconds + (buffer_minutes * 60))

        # Try the estimated departure time with traffic
        traffic_result = await google_maps_service.calculate_distance_matrix(
            origins=[origin],
            destinations=[destination],
            mode=mode,
            departure_time=estimated_departure
        )

        if (traffic_result["results"] and
            traffic_result["results"][0] and
            traffic_result["results"][0][0]["status"] == "OK"):

            traffic_info = traffic_result["results"][0][0]
            if traffic_info.get("duration_in_traffic_seconds"):
                actual_duration = traffic_info["duration_in_traffic_seconds"]

                # Refine departure time based on traffic
                total_duration_seconds = actual_duration + (buffer_minutes * 60)
                recommended_departure = arrival_time - timedelta(seconds=total_duration_seconds)

                confidence = "high"
                traffic_delay = actual_duration - base_duration_seconds
            else:
                # Fall back to base duration
                total_duration_seconds = base_duration_seconds + (buffer_minutes * 60)
                recommended_departure = arrival_time - timedelta(seconds=total_duration_seconds)
                actual_duration = base_duration_seconds
                confidence = "medium"
                traffic_delay = 0
        else:
            # Fall back to base calculation
            total_duration_seconds = base_duration_seconds + (buffer_minutes * 60)
            recommended_departure = arrival_time - timedelta(seconds=total_duration_seconds)
            actual_duration = base_duration_seconds
            confidence = "medium"
            traffic_delay = 0
    else:
        # For transit, use base duration
        total_duration_seconds = base_duration_seconds + (buffer_minutes * 60)
        recommended_departure = arrival_time - timedelta(seconds=total_duration_seconds)
        actual_duration = base_duration_seconds
        confidence = "medium"
        traffic_delay = 0

    # Geocode locations for response
    try:
        origin_info = await google_maps_service.geocode_location(origin)
        destination_info = await google_maps_service.geocode_location(destination)
    except Exception as e:
        logger.warning("Could not geocode locations", error=str(e))
        origin_info = {"address": origin, "latitude": None, "longitude": None}
        destination_info = {"address": destination, "latitude": None, "longitude": None}

    result = {
        "origin": origin_info,
        "destination": destination_info,
        "arrival_time": arrival_time.isoformat(),
        "recommended_departure_time": recommended_departure.isoformat(),
        "travel_duration_seconds": actual_duration,
        "buffer_minutes": buffer_minutes,
        "total_duration_seconds": total_duration_seconds,
        "transport_mode": mode,
        "distance_meters": distance_meters,
        "confidence": confidence,
        "recommendations": _get_departure_recommendations(mode, actual_duration, buffer_minutes),
        "summary": {
            "departure_time_text": _format_time(recommended_departure),
            "arrival_time_text": _format_time(arrival_time),
            "travel_duration_text": _format_duration(actual_duration),
            "total_duration_text": _format_duration(total_duration_seconds),
            "distance_text": _format_distance(distance_meters)
        }
    }

    # Add traffic information if applicable
    if mode == "driving" and traffic_delay > 0:
        result["traffic_info"] = {
            "expected_delay_seconds": traffic_delay,
            "delay_text": _format_duration(traffic_delay),
            "base_duration_seconds": base_duration_seconds,
            "base_duration_text": _format_duration(base_duration_seconds)
        }

    return result


def _get_departure_recommendations(mode: str, travel_duration_seconds: int, buffer_minutes: int) -> List[str]:
    """Generate departure time recommendations based on mode and duration."""
    recommendations = []

    duration_minutes = travel_duration_seconds / 60

    if mode == "driving":
        if buffer_minutes < 15 and duration_minutes > 30:
            recommendations.append("Consider adding more buffer time for longer drives due to unexpected delays")

        if duration_minutes > 60:
            recommendations.append("For drives over 1 hour, check traffic conditions before departing")

        recommendations.append("Check for accidents or road closures before leaving")

        if duration_minutes > 120:
            recommendations.append("Plan for rest stops on longer journeys")

    elif mode == "transit":
        recommendations.append("Check public transit schedules for any service disruptions")
        recommendations.append("Allow extra time for transfers and potential delays")

        if buffer_minutes < 10:
            recommendations.append("Consider adding more buffer time for public transit reliability")

    elif mode == "walking":
        if duration_minutes > 30:
            recommendations.append("Check weather conditions for your walk")

        if duration_minutes > 60:
            recommendations.append("Consider bringing water for longer walks")

    elif mode == "cycling":
        recommendations.append("Check weather conditions and bring appropriate gear")

        if duration_minutes > 45:
            recommendations.append("Ensure your bike is in good condition for longer rides")

    # General recommendations
    if buffer_minutes > 30:
        recommendations.append("You have a generous buffer - consider if you can leave a bit later")
    elif buffer_minutes < 5:
        recommendations.append("Very tight timing - consider leaving earlier for safety")

    return recommendations


def _format_time(dt: datetime) -> str:
    """Format datetime for human-readable display."""
    return dt.strftime("%I:%M %p on %B %d, %Y").replace(" 0", " ")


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