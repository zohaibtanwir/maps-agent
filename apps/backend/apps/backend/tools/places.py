"""
Search nearby places tool for the Maps Chatbot.
Provides business discovery with filtering and detailed place information.
"""

import time
from typing import Dict, Any, Optional, List

from anthropic.types import ToolParam

from core.logging import get_logger, log_tool_execution
from core.exceptions import ToolExecutionError, ValidationError
from services.places import google_places_service


logger = get_logger(__name__)


# Tool schema for Claude function calling
SEARCH_NEARBY_PLACES_TOOL: ToolParam = {
    "name": "search_nearby_places",
    "description": "Find businesses and places near a location with filtering options for category, rating, and price",
    "input_schema": {
        "type": "object",
        "properties": {
            "location": {
                "type": "string",
                "description": "Search location (address, place name, or coordinates)"
            },
            "category": {
                "type": "string",
                "enum": ["restaurant", "cafe", "coffee", "gas_station", "pharmacy", "hospital", "bank", "atm", "shopping_mall", "hotel", "tourist_attraction"],
                "description": "Type of place to search for"
            },
            "cuisine": {
                "type": "string",
                "description": "Cuisine type for restaurants (e.g., italian, mexican, asian, indian)"
            },
            "radius": {
                "type": "integer",
                "description": "Search radius in meters (100-50000)",
                "default": 5000,
                "minimum": 100,
                "maximum": 50000
            },
            "min_rating": {
                "type": "number",
                "description": "Minimum rating filter (1.0-5.0)",
                "minimum": 1.0,
                "maximum": 5.0
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results (1-60)",
                "default": 20,
                "minimum": 1,
                "maximum": 60
            },
            "open_now": {
                "type": "boolean",
                "description": "Only show currently open places",
                "default": False
            },
            "price_level": {
                "type": "array",
                "items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 4
                },
                "description": "Price levels to include (1=cheap, 2=moderate, 3=expensive, 4=very expensive)"
            }
        },
        "required": ["location", "category"]
    }
}


async def search_nearby_places(
    location: str,
    category: str,
    cuisine: Optional[str] = None,
    radius: int = 5000,
    min_rating: Optional[float] = None,
    max_results: int = 20,
    open_now: bool = False,
    price_level: Optional[List[int]] = None
) -> Dict[str, Any]:
    """
    Search for nearby places based on category and filters.

    Args:
        location: Search location (address, place name, or coordinates)
        category: Place category to search for
        cuisine: Cuisine type for restaurants
        radius: Search radius in meters
        min_rating: Minimum rating filter
        max_results: Maximum number of results
        open_now: Only show currently open places
        price_level: Price levels to include

    Returns:
        Search results with place information and recommendations

    Raises:
        ToolExecutionError: If the tool execution fails
    """
    start_time = time.time()
    tool_name = "search_nearby_places"

    try:
        logger.info(
            "Executing search_nearby_places tool",
            location=location,
            category=category,
            cuisine=cuisine,
            radius=radius,
            min_rating=min_rating,
            max_results=max_results,
            open_now=open_now
        )

        # Validate inputs
        if not location.strip():
            raise ValidationError("Location cannot be empty")

        if radius < 100 or radius > 50000:
            raise ValidationError("Radius must be between 100 and 50,000 meters")

        if min_rating and (min_rating < 1.0 or min_rating > 5.0):
            raise ValidationError("Min rating must be between 1.0 and 5.0")

        if max_results < 1 or max_results > 60:
            raise ValidationError("Max results must be between 1 and 60")

        if price_level:
            for level in price_level:
                if level not in [1, 2, 3, 4]:
                    raise ValidationError("Price level must be 1, 2, 3, or 4")

        # Call Google Places service
        result = await google_places_service.search_nearby_places(
            location=location,
            category=category,
            cuisine=cuisine,
            radius=radius,
            min_rating=min_rating,
            max_results=max_results,
            open_now=open_now,
            price_level=price_level
        )

        # Enhance the result with additional information
        enhanced_result = _enhance_places_result(result, category, cuisine)

        duration = time.time() - start_time
        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=True,
            category=category,
            num_results=len(enhanced_result["places"]),
            radius=radius
        )

        logger.info(
            "search_nearby_places tool completed successfully",
            duration_ms=round(duration * 1000, 2),
            num_results=len(enhanced_result["places"])
        )

        return enhanced_result

    except ValidationError as e:
        duration = time.time() - start_time
        error_msg = f"Validation error in search_nearby_places: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("search_nearby_places validation error", error=str(e))
        raise ToolExecutionError(
            message=error_msg,
            tool_name=tool_name,
            tool_parameters={
                "location": location,
                "category": category,
                "radius": radius
            }
        )

    except Exception as e:
        duration = time.time() - start_time
        error_msg = f"Error in search_nearby_places: {str(e)}"

        log_tool_execution(
            tool_name=tool_name,
            duration=duration,
            success=False,
            error_message=error_msg
        )

        logger.error("search_nearby_places tool error", error=str(e))
        raise ToolExecutionError(
            message=error_msg,
            tool_name=tool_name,
            tool_parameters={
                "location": location,
                "category": category,
                "radius": radius
            }
        )


def _enhance_places_result(result: Dict[str, Any], category: str, cuisine: Optional[str]) -> Dict[str, Any]:
    """
    Enhance places search result with additional information and analysis.

    Args:
        result: Raw places search result
        category: Search category
        cuisine: Cuisine type if applicable

    Returns:
        Enhanced result with analysis and recommendations
    """
    enhanced = result.copy()

    # Add search summary
    enhanced["search_summary"] = {
        "category": category,
        "cuisine": cuisine,
        "total_found": len(enhanced["places"]),
        "search_radius_km": enhanced["radius_meters"] / 1000,
        "average_rating": _calculate_average_rating(enhanced["places"]),
        "price_range": _analyze_price_range(enhanced["places"])
    }

    # Add place analysis
    if enhanced["places"]:
        enhanced["analysis"] = _analyze_places(enhanced["places"], category)

        # Add recommendations
        enhanced["recommendations"] = _generate_place_recommendations(enhanced["places"], category, cuisine)

        # Enhance individual place information
        for place in enhanced["places"]:
            place["enhanced_info"] = _enhance_place_info(place, category)

    else:
        enhanced["suggestions"] = _get_no_results_suggestions(category, cuisine, enhanced["radius_meters"])

    return enhanced


def _calculate_average_rating(places: List[Dict[str, Any]]) -> Optional[float]:
    """Calculate average rating of places."""
    ratings = [place["rating"] for place in places if place.get("rating")]
    if ratings:
        return round(sum(ratings) / len(ratings), 1)
    return None


def _analyze_price_range(places: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze price range distribution of places."""
    price_levels = [place["price_level"] for place in places if place.get("price_level")]

    if not price_levels:
        return {"available": False}

    price_distribution = {}
    for level in [1, 2, 3, 4]:
        count = price_levels.count(level)
        if count > 0:
            price_distribution[f"level_{level}"] = count

    price_labels = {1: "inexpensive", 2: "moderate", 3: "expensive", 4: "very expensive"}

    return {
        "available": True,
        "distribution": price_distribution,
        "most_common": price_labels.get(max(set(price_levels), key=price_levels.count)),
        "range": f"{price_labels.get(min(price_levels))} to {price_labels.get(max(price_levels))}"
    }


def _analyze_places(places: List[Dict[str, Any]], category: str) -> Dict[str, Any]:
    """Analyze places to provide insights."""
    analysis = {}

    # Find highest rated place
    rated_places = [p for p in places if p.get("rating")]
    if rated_places:
        highest_rated = max(rated_places, key=lambda x: x["rating"])
        analysis["highest_rated"] = {
            "name": highest_rated["name"],
            "rating": highest_rated["rating"],
            "address": highest_rated["address"]
        }

    # Find closest place
    places_with_distance = [p for p in places if p.get("distance_meters")]
    if places_with_distance:
        closest = min(places_with_distance, key=lambda x: x["distance_meters"])
        analysis["closest"] = {
            "name": closest["name"],
            "distance_meters": closest["distance_meters"],
            "distance_text": _format_distance(closest["distance_meters"]),
            "address": closest["address"]
        }

    # Category-specific analysis
    if category == "restaurant":
        analysis["cuisine_variety"] = _analyze_cuisine_variety(places)

    return analysis


def _analyze_cuisine_variety(places: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze cuisine variety in restaurant results."""
    # Extract cuisine types from place types
    cuisine_types = set()

    for place in places:
        types = place.get("types", [])
        for place_type in types:
            if "restaurant" in place_type.lower() or "food" in place_type.lower():
                cuisine_types.add(place_type.replace("_", " ").title())

    return {
        "variety_score": min(len(cuisine_types) / 5, 1.0),  # Normalize to 0-1
        "available_cuisines": list(cuisine_types)[:10]  # Limit to top 10
    }


def _generate_place_recommendations(places: List[Dict[str, Any]], category: str, cuisine: Optional[str]) -> List[str]:
    """Generate recommendations based on search results."""
    recommendations = []

    if not places:
        return ["Try expanding your search radius or adjusting your filters"]

    # Rating-based recommendations
    high_rated = [p for p in places if p.get("rating", 0) >= 4.5]
    if high_rated:
        recommendations.append(f"Found {len(high_rated)} highly rated {category}s (4.5+ stars)")

    # Distance-based recommendations
    close_places = [p for p in places if p.get("distance_meters", float('inf')) <= 1000]
    if close_places:
        recommendations.append(f"{len(close_places)} {category}s are within walking distance (1km)")

    # Category-specific recommendations
    if category == "restaurant":
        if cuisine:
            recommendations.append(f"Results filtered for {cuisine} cuisine")
        else:
            recommendations.append("Consider specifying a cuisine type for more targeted results")

        # Opening hours recommendation
        open_places = [p for p in places if p.get("opening_hours", {}).get("open_now")]
        if open_places:
            recommendations.append(f"{len(open_places)} restaurants are currently open")

    elif category == "coffee" or category == "cafe":
        recommendations.append("Consider checking opening hours as cafe hours can vary")

    elif category == "gas_station":
        recommendations.append("Check if stations offer the fuel type you need")

    # Price recommendations
    budget_places = [p for p in places if p.get("price_level", 0) <= 2]
    if budget_places and len(budget_places) > len(places) / 2:
        recommendations.append("Many budget-friendly options available")

    return recommendations


def _enhance_place_info(place: Dict[str, Any], category: str) -> Dict[str, Any]:
    """Enhance individual place information."""
    enhanced = {}

    # Add convenience information
    if place.get("distance_meters"):
        distance_km = place["distance_meters"] / 1000
        if distance_km <= 0.5:
            enhanced["walking_distance"] = "Very close - easy walk"
        elif distance_km <= 1.0:
            enhanced["walking_distance"] = "Short walk"
        elif distance_km <= 2.0:
            enhanced["walking_distance"] = "Moderate walk"
        else:
            enhanced["walking_distance"] = "Consider driving or transit"

    # Add rating context
    if place.get("rating"):
        rating = place["rating"]
        if rating >= 4.5:
            enhanced["rating_context"] = "Excellent"
        elif rating >= 4.0:
            enhanced["rating_context"] = "Very good"
        elif rating >= 3.5:
            enhanced["rating_context"] = "Good"
        elif rating >= 3.0:
            enhanced["rating_context"] = "Average"
        else:
            enhanced["rating_context"] = "Below average"

    # Add price context
    if place.get("price_level"):
        price_context = {
            1: "Budget-friendly",
            2: "Moderately priced",
            3: "Upscale",
            4: "High-end"
        }
        enhanced["price_context"] = price_context.get(place["price_level"])

    # Category-specific enhancements
    if category == "restaurant":
        if place.get("opening_hours", {}).get("open_now"):
            enhanced["availability"] = "Currently open"
        else:
            enhanced["availability"] = "Check opening hours"

    return enhanced


def _get_no_results_suggestions(category: str, cuisine: Optional[str], radius: int) -> List[str]:
    """Generate suggestions when no results are found."""
    suggestions = [
        f"Try expanding the search radius beyond {radius/1000:.1f}km",
        "Check if the location is correct",
        "Try a different category or remove filters"
    ]

    if category == "restaurant" and cuisine:
        suggestions.append(f"Try searching for '{category}' without specifying '{cuisine}' cuisine")

    if radius < 5000:
        suggestions.append("Try increasing the search radius to 5-10km")

    return suggestions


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