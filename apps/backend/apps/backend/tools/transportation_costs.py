"""
Compare transportation costs tool for the Maps Chatbot.
Provides cost analysis across different transportation methods.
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
COMPARE_TRANSPORTATION_COSTS_TOOL: ToolParam = {
    "name": "compare_transportation_costs",
    "description": "Compare costs across different transportation methods including driving, public transit, rideshare, and parking",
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
            "include_parking": {
                "type": "boolean",
                "description": "Include parking costs for driving",
                "default": True
            },
            "include_rideshare": {
                "type": "boolean",
                "description": "Include rideshare cost estimates",
                "default": True
            },
            "include_public_transit": {
                "type": "boolean",
                "description": "Include public transit costs",
                "default": True
            },
            "departure_time": {
                "type": "string",
                "description": "Departure time in ISO format (affects pricing for rideshare)"
            }
        },
        "required": ["origin", "destination"]
    }
}


async def compare_transportation_costs(
    origin: str,
    destination: str,
    include_parking: bool = True,
    include_rideshare: bool = True,
    include_public_transit: bool = True,
    departure_time: Optional[str] = None
) -> Dict[str, Any]:
    """
    Compare costs across different transportation methods.

    Args:
        origin: Starting location
        destination: Destination location
        include_parking: Include parking costs for driving
        include_rideshare: Include rideshare cost estimates
        include_public_transit: Include public transit costs
        departure_time: Departure time in ISO format

    Returns:
        Transportation cost comparison with recommendations

    Raises:
        ToolExecutionError: If the tool execution fails
    """
    start_time = time.time()
    tool_name = "compare_transportation_costs"

    try:
        logger.info(
            "Executing compare_transportation_costs tool",
            origin=origin,
            destination=destination,
            include_parking=include_parking,
            include_rideshare=include_rideshare,
            include_public_transit=include_public_transit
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

        # Get distance and time information for all modes
        transportation_data = await _get_transportation_data(origin, destination, parsed_departure_time)

        # Calculate costs for each transportation method
        cost_options = []

        # Driving costs
        if transportation_data.get("driving"):
            driving_option = await _calculate_driving_costs(
                transportation_data["driving"],
                include_parking,
                origin,
                destination
            )
            cost_options.append(driving_option)

        # Public transit costs
        if include_public_transit and transportation_data.get("transit"):
            transit_option = await _calculate_transit_costs(
                transportation_data["transit"],
                origin,
                destination
            )
            cost_options.append(transit_option)

        # Rideshare costs
        if include_rideshare and transportation_data.get("driving"):
            rideshare_options = await _calculate_rideshare_costs(
                transportation_data["driving"],
                parsed_departure_time
            )
            cost_options.extend(rideshare_options)

        # Walking (always free)
        if transportation_data.get("walking"):
            walking_option = _calculate_walking_costs(transportation_data["walking"])
            cost_options.append(walking_option)

        # Cycling costs
        if transportation_data.get("cycling"):
            cycling_option = _calculate_cycling_costs(transportation_data["cycling"])
            cost_options.append(cycling_option)

        # Sort options by total cost
        cost_options.sort(key=lambda x: x.get("cost_usd", float('inf')))

        # Generate recommendations
        recommendations = _generate_cost_recommendations(cost_options)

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
            "departure_time": departure_time,
            "comparison_timestamp": datetime.utcnow().isoformat(),
            "options": cost_options,
            "recommendations": recommendations,
            "analysis": _analyze_cost_options(cost_options)
        }

        duration = time.time() - start_time
        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=True,
            num_options=len(cost_options)
        )

        logger.info(
            "compare_transportation_costs tool completed successfully",
            duration_ms=round(duration * 1000, 2),
            num_options=len(cost_options)
        )

        return result

    except ValidationError as e:
        duration = time.time() - start_time
        error_msg = f"Validation error in compare_transportation_costs: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("compare_transportation_costs validation error", error=str(e))
        raise ToolExecutionError(
            message=error_msg,
            tool_name=tool_name,
            tool_parameters={
                "origin": origin,
                "destination": destination
            }
        )

    except Exception as e:
        duration = time.time() - start_time
        error_msg = f"Error in compare_transportation_costs: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("compare_transportation_costs tool error", error=str(e))
        raise ToolExecutionError(
            message=error_msg,
            tool_name=tool_name,
            tool_parameters={
                "origin": origin,
                "destination": destination
            }
        )


async def _get_transportation_data(origin: str, destination: str, departure_time: Optional[datetime]) -> Dict[str, Any]:
    """Get transportation data for all modes."""
    transportation_data = {}

    modes = ["driving", "walking", "transit", "cycling"]

    for mode in modes:
        try:
            result = await google_maps_service.calculate_distance_matrix(
                origins=[origin],
                destinations=[destination],
                mode=mode,
                departure_time=departure_time if mode in ["driving", "transit"] else None
            )

            if (result["results"] and
                result["results"][0] and
                result["results"][0][0]["status"] == "OK"):
                transportation_data[mode] = result["results"][0][0]

        except Exception as e:
            logger.warning(f"Could not get {mode} data", error=str(e))

    return transportation_data


async def _calculate_driving_costs(
    driving_data: Dict[str, Any],
    include_parking: bool,
    origin: str,
    destination: str
) -> Dict[str, Any]:
    """Calculate driving costs including fuel and parking."""
    distance_km = driving_data["distance_meters"] / 1000
    duration_seconds = driving_data["duration_seconds"]

    # Fuel cost calculation (assumes average car, $3.50/gallon, 25 MPG)
    fuel_cost_per_mile = 3.50 / 25  # $0.14 per mile
    distance_miles = distance_km * 0.621371
    fuel_cost = distance_miles * fuel_cost_per_mile

    # Parking cost estimation (varies by area)
    parking_cost = 0
    if include_parking:
        parking_cost = _estimate_parking_cost(destination)

    # Vehicle wear and tear (estimate $0.20 per mile)
    wear_cost = distance_miles * 0.20

    total_cost = fuel_cost + parking_cost + wear_cost

    return {
        "mode": "driving",
        "duration_seconds": duration_seconds,
        "distance_meters": driving_data["distance_meters"],
        "cost_usd": round(total_cost, 2),
        "cost_breakdown": {
            "fuel": round(fuel_cost, 2),
            "parking": round(parking_cost, 2),
            "wear_and_tear": round(wear_cost, 2)
        },
        "additional_info": {
            "fuel_efficiency_mpg": 25,
            "gas_price_per_gallon": 3.50,
            "distance_miles": round(distance_miles, 1),
            "includes_parking": include_parking
        }
    }


async def _calculate_transit_costs(
    transit_data: Dict[str, Any],
    origin: str,
    destination: str
) -> Dict[str, Any]:
    """Calculate public transit costs."""
    duration_seconds = transit_data["duration_seconds"]
    distance_meters = transit_data["distance_meters"]

    # Estimate transit fare (varies by city, assuming $2.50 average)
    base_fare = 2.50

    # Distance-based adjustment
    distance_km = distance_meters / 1000
    if distance_km > 20:
        # Longer distance might require zone changes
        transit_cost = base_fare * 1.5
    elif distance_km > 10:
        transit_cost = base_fare * 1.2
    else:
        transit_cost = base_fare

    return {
        "mode": "public_transit",
        "duration_seconds": duration_seconds,
        "distance_meters": distance_meters,
        "cost_usd": round(transit_cost, 2),
        "cost_breakdown": {
            "base_fare": round(base_fare, 2),
            "distance_adjustment": round(transit_cost - base_fare, 2)
        },
        "additional_info": {
            "estimated_fare": True,
            "may_require_transfers": distance_km > 10,
            "check_local_transit_app": True
        }
    }


async def _calculate_rideshare_costs(
    driving_data: Dict[str, Any],
    departure_time: Optional[datetime]
) -> List[Dict[str, Any]]:
    """Calculate rideshare costs for different services."""
    distance_km = driving_data["distance_meters"] / 1000
    duration_minutes = driving_data["duration_seconds"] / 60

    # Base rideshare pricing (estimates for US market)
    uber_base = 2.50
    uber_per_mile = 1.20
    uber_per_minute = 0.20

    lyft_base = 2.00
    lyft_per_mile = 1.15
    lyft_per_minute = 0.18

    distance_miles = distance_km * 0.621371

    # Calculate base costs
    uber_cost = uber_base + (distance_miles * uber_per_mile) + (duration_minutes * uber_per_minute)
    lyft_cost = lyft_base + (distance_miles * lyft_per_mile) + (duration_minutes * lyft_per_minute)

    # Apply surge pricing if during peak hours
    surge_multiplier = _get_surge_multiplier(departure_time)

    uber_cost_final = uber_cost * surge_multiplier
    lyft_cost_final = lyft_cost * surge_multiplier

    options = [
        {
            "mode": "rideshare_uber",
            "duration_seconds": driving_data["duration_seconds"],
            "distance_meters": driving_data["distance_meters"],
            "cost_usd": round(uber_cost_final, 2),
            "cost_breakdown": {
                "base_fare": uber_base,
                "distance_charge": round(distance_miles * uber_per_mile, 2),
                "time_charge": round(duration_minutes * uber_per_minute, 2),
                "surge_multiplier": surge_multiplier
            },
            "additional_info": {
                "service": "Uber",
                "estimated_cost": True,
                "surge_pricing_applied": surge_multiplier > 1.0
            }
        },
        {
            "mode": "rideshare_lyft",
            "duration_seconds": driving_data["duration_seconds"],
            "distance_meters": driving_data["distance_meters"],
            "cost_usd": round(lyft_cost_final, 2),
            "cost_breakdown": {
                "base_fare": lyft_base,
                "distance_charge": round(distance_miles * lyft_per_mile, 2),
                "time_charge": round(duration_minutes * lyft_per_minute, 2),
                "surge_multiplier": surge_multiplier
            },
            "additional_info": {
                "service": "Lyft",
                "estimated_cost": True,
                "surge_pricing_applied": surge_multiplier > 1.0
            }
        }
    ]

    return options


def _calculate_walking_costs(walking_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate walking costs (free, but include time value)."""
    duration_seconds = walking_data["duration_seconds"]
    distance_meters = walking_data["distance_meters"]

    return {
        "mode": "walking",
        "duration_seconds": duration_seconds,
        "distance_meters": distance_meters,
        "cost_usd": 0.00,
        "cost_breakdown": {
            "monetary_cost": 0.00
        },
        "additional_info": {
            "health_benefits": True,
            "weather_dependent": True,
            "no_parking_needed": True
        }
    }


def _calculate_cycling_costs(cycling_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate cycling costs (minimal costs for bike maintenance)."""
    duration_seconds = cycling_data["duration_seconds"]
    distance_meters = cycling_data["distance_meters"]
    distance_miles = (distance_meters / 1000) * 0.621371

    # Minimal cost for bike wear and maintenance (~$0.05 per mile)
    maintenance_cost = distance_miles * 0.05

    return {
        "mode": "cycling",
        "duration_seconds": duration_seconds,
        "distance_meters": distance_meters,
        "cost_usd": round(maintenance_cost, 2),
        "cost_breakdown": {
            "maintenance": round(maintenance_cost, 2)
        },
        "additional_info": {
            "health_benefits": True,
            "weather_dependent": True,
            "no_parking_fees": True,
            "bike_maintenance_cost": True
        }
    }


def _estimate_parking_cost(destination: str) -> float:
    """Estimate parking costs based on destination area."""
    # Simple heuristic based on destination keywords
    destination_lower = destination.lower()

    if any(keyword in destination_lower for keyword in ["downtown", "city center", "financial district"]):
        return 15.00  # High urban parking cost
    elif any(keyword in destination_lower for keyword in ["mall", "shopping", "airport"]):
        return 8.00   # Commercial parking
    elif any(keyword in destination_lower for keyword in ["university", "college", "hospital"]):
        return 5.00   # Institutional parking
    else:
        return 3.00   # General suburban parking


def _get_surge_multiplier(departure_time: Optional[datetime]) -> float:
    """Calculate surge pricing multiplier based on time."""
    if not departure_time:
        return 1.0

    hour = departure_time.hour
    day_of_week = departure_time.weekday()  # 0 = Monday, 6 = Sunday

    # Peak hours: weekday rush hours and weekend evenings
    if day_of_week < 5:  # Weekday
        if 7 <= hour <= 9 or 17 <= hour <= 19:  # Rush hours
            return 1.3
        elif 22 <= hour <= 2:  # Late night
            return 1.2
    else:  # Weekend
        if 19 <= hour <= 23:  # Weekend evening
            return 1.4
        elif 1 <= hour <= 3:  # Late night weekend
            return 1.5

    return 1.0


def _generate_cost_recommendations(options: List[Dict[str, Any]]) -> List[str]:
    """Generate cost-based recommendations."""
    recommendations = []

    if not options:
        return ["No transportation options available"]

    cheapest = options[0]
    most_expensive = max(options, key=lambda x: x.get("cost_usd", 0))

    # Cost comparison
    if cheapest["cost_usd"] == 0:
        recommendations.append(f"Walking or cycling are free options if time permits")
    else:
        recommendations.append(f"Most economical option: {cheapest['mode']} at ${cheapest['cost_usd']:.2f}")

    # Time vs cost trade-offs
    fastest = min(options, key=lambda x: x["duration_seconds"])
    if fastest != cheapest:
        time_diff = (fastest["duration_seconds"] - cheapest["duration_seconds"]) / 60
        cost_diff = fastest.get("cost_usd", 0) - cheapest.get("cost_usd", 0)
        if cost_diff > 0:
            recommendations.append(
                f"Fastest option ({fastest['mode']}) costs ${cost_diff:.2f} more but saves {time_diff:.0f} minutes"
            )

    # Specific recommendations
    driving_options = [opt for opt in options if opt["mode"] == "driving"]
    if driving_options and driving_options[0].get("cost_breakdown", {}).get("parking", 0) > 10:
        recommendations.append("High parking costs detected - consider public transit or rideshare")

    rideshare_options = [opt for opt in options if "rideshare" in opt["mode"]]
    if len(rideshare_options) >= 2:
        uber = next((opt for opt in rideshare_options if "uber" in opt["mode"]), None)
        lyft = next((opt for opt in rideshare_options if "lyft" in opt["mode"]), None)
        if uber and lyft:
            if abs(uber["cost_usd"] - lyft["cost_usd"]) < 2:
                recommendations.append("Uber and Lyft prices are similar - check both apps for current rates")

    return recommendations


def _analyze_cost_options(options: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze cost options to provide insights."""
    if not options:
        return {}

    costs = [opt.get("cost_usd", 0) for opt in options if opt.get("cost_usd") is not None]
    times = [opt["duration_seconds"] for opt in options]

    analysis = {
        "total_options": len(options),
        "cost_range": {
            "min": min(costs) if costs else 0,
            "max": max(costs) if costs else 0,
            "spread": max(costs) - min(costs) if costs else 0
        },
        "time_range": {
            "fastest_minutes": min(times) / 60 if times else 0,
            "slowest_minutes": max(times) / 60 if times else 0
        }
    }

    # Add cost per minute analysis
    cost_per_minute = []
    for opt in options:
        cost = opt.get("cost_usd", 0)
        minutes = opt["duration_seconds"] / 60
        if minutes > 0:
            cost_per_minute.append(cost / minutes)

    if cost_per_minute:
        analysis["efficiency"] = {
            "best_cost_per_minute": min(cost_per_minute),
            "worst_cost_per_minute": max(cost_per_minute)
        }

    return analysis