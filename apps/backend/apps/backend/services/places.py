"""
Google Places API service for the Maps Chatbot.
Handles business search, place details, and location-based discovery.
"""

import time
from typing import List, Dict, Any, Optional
import googlemaps
from googlemaps.exceptions import ApiError, TransportError, Timeout

from core.config import settings
from core.exceptions import GoogleMapsError, ValidationError
from core.logging import get_logger


logger = get_logger(__name__)


class GooglePlacesService:
    """
    Service for interacting with Google Places API.
    Provides methods for searching nearby businesses and getting place details.
    """

    def __init__(self):
        """Initialize Google Places client."""
        try:
            self.client = googlemaps.Client(key=settings.google_maps_api_key)
            logger.info("Google Places client initialized successfully")
        except Exception as e:
            logger.error("Failed to initialize Google Places client", error=str(e))
            raise GoogleMapsError(f"Failed to initialize Google Places client: {str(e)}")

    async def search_nearby_places(
        self,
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
            location: Center location for search (address or coordinates)
            category: Place category (restaurant, cafe, gas_station, etc.)
            cuisine: Cuisine type for restaurants
            radius: Search radius in meters (max 50000)
            min_rating: Minimum rating filter (1-5)
            max_results: Maximum number of results to return
            open_now: Only return currently open places
            price_level: Price levels to include (1-4)

        Returns:
            Search results with place information

        Raises:
            GoogleMapsError: If the search fails
            ValidationError: If parameters are invalid
        """
        try:
            # Validate parameters
            if radius > 50000:
                raise ValidationError("Radius cannot exceed 50,000 meters")

            if min_rating and not (1.0 <= min_rating <= 5.0):
                raise ValidationError("Min rating must be between 1.0 and 5.0")

            if max_results > 60:
                raise ValidationError("Max results cannot exceed 60")

            # First, geocode the location if it's an address
            if not self._is_coordinates(location):
                geocode_result = await self._geocode_location(location)
                search_location = (geocode_result["latitude"], geocode_result["longitude"])
                location_info = geocode_result
            else:
                # Parse coordinates
                lat, lng = self._parse_coordinates(location)
                search_location = (lat, lng)
                location_info = {
                    "address": f"{lat}, {lng}",
                    "latitude": lat,
                    "longitude": lng
                }

            logger.info(
                "Searching nearby places",
                location=location,
                category=category,
                radius=radius,
                max_results=max_results
            )

            # Prepare search query
            query = self._build_search_query(category, cuisine)

            # Perform the search
            start_time = time.time()

            if category in ["restaurant", "cafe", "coffee"]:
                # Use text search for food places with cuisine
                if cuisine:
                    query = f"{cuisine} {query}"

                results = self.client.places(
                    query=query,
                    location=search_location,
                    radius=radius,
                    open_now=open_now,
                    type=self._map_category_to_type(category)
                )
            else:
                # Use nearby search for other places
                results = self.client.places_nearby(
                    location=search_location,
                    radius=radius,
                    type=self._map_category_to_type(category),
                    open_now=open_now
                )

            duration = time.time() - start_time

            if not results.get("results"):
                logger.info("No places found for search criteria")
                return {
                    "search_location": location_info,
                    "category": category,
                    "radius_meters": radius,
                    "places": [],
                    "total_results": 0
                }

            # Filter and format results
            places = self._filter_and_format_places(
                results["results"],
                search_location,
                min_rating,
                price_level,
                max_results
            )

            logger.info(
                "Places search completed",
                duration_ms=round(duration * 1000, 2),
                total_found=len(results["results"]),
                filtered_results=len(places)
            )

            return {
                "search_location": location_info,
                "category": category,
                "radius_meters": radius,
                "places": places,
                "total_results": len(places)
            }

        except ApiError as e:
            logger.error("Google Places API error", error=str(e))
            raise GoogleMapsError(f"Places API error: {str(e)}", api_endpoint="places_search")

        except Exception as e:
            logger.error("Unexpected error in places search", error=str(e))
            raise GoogleMapsError(f"Unexpected error: {str(e)}", api_endpoint="places_search")

    async def get_place_details(self, place_id: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific place.

        Args:
            place_id: Google Places ID

        Returns:
            Detailed place information

        Raises:
            GoogleMapsError: If the request fails
        """
        try:
            logger.info("Getting place details", place_id=place_id)

            start_time = time.time()

            result = self.client.place(
                place_id=place_id,
                fields=[
                    "place_id", "name", "formatted_address", "geometry",
                    "rating", "user_ratings_total", "price_level", "types",
                    "formatted_phone_number", "website", "opening_hours",
                    "photos", "reviews"
                ]
            )

            duration = time.time() - start_time

            logger.info(
                "Place details retrieved",
                duration_ms=round(duration * 1000, 2),
                place_id=place_id
            )

            return self._format_place_details(result["result"])

        except ApiError as e:
            logger.error("Google Places API error in place details", error=str(e))
            raise GoogleMapsError(f"Place details API error: {str(e)}", api_endpoint="place_details")

        except Exception as e:
            logger.error("Unexpected error in place details", error=str(e))
            raise GoogleMapsError(f"Unexpected error: {str(e)}", api_endpoint="place_details")

    async def _geocode_location(self, address: str) -> Dict[str, Any]:
        """Geocode an address to coordinates."""
        from .maps import google_maps_service
        return await google_maps_service.geocode_location(address)

    def _is_coordinates(self, location: str) -> bool:
        """Check if location string is coordinates."""
        try:
            parts = location.split(",")
            if len(parts) == 2:
                float(parts[0].strip())
                float(parts[1].strip())
                return True
        except ValueError:
            pass
        return False

    def _parse_coordinates(self, location: str) -> tuple:
        """Parse coordinate string to lat, lng tuple."""
        parts = location.split(",")
        return float(parts[0].strip()), float(parts[1].strip())

    def _build_search_query(self, category: str, cuisine: Optional[str] = None) -> str:
        """Build search query based on category and cuisine."""
        category_queries = {
            "restaurant": "restaurant",
            "cafe": "cafe",
            "coffee": "coffee shop",
            "gas_station": "gas station",
            "pharmacy": "pharmacy",
            "hospital": "hospital",
            "bank": "bank",
            "atm": "ATM",
            "shopping_mall": "shopping mall",
            "hotel": "hotel",
            "tourist_attraction": "tourist attraction"
        }

        base_query = category_queries.get(category, category)

        if cuisine and category == "restaurant":
            return f"{cuisine} {base_query}"

        return base_query

    def _map_category_to_type(self, category: str) -> str:
        """Map category to Google Places type."""
        type_mapping = {
            "restaurant": "restaurant",
            "cafe": "cafe",
            "coffee": "cafe",
            "gas_station": "gas_station",
            "pharmacy": "pharmacy",
            "hospital": "hospital",
            "bank": "bank",
            "atm": "atm",
            "shopping_mall": "shopping_mall",
            "hotel": "lodging",
            "tourist_attraction": "tourist_attraction"
        }

        return type_mapping.get(category, "establishment")

    def _filter_and_format_places(
        self,
        places: List[Dict],
        search_location: tuple,
        min_rating: Optional[float],
        price_level: Optional[List[int]],
        max_results: int
    ) -> List[Dict[str, Any]]:
        """Filter and format places results."""
        formatted_places = []

        for place in places:
            # Apply rating filter
            if min_rating and place.get("rating", 0) < min_rating:
                continue

            # Apply price level filter
            if price_level and place.get("price_level") not in price_level:
                continue

            formatted_place = {
                "place_id": place["place_id"],
                "name": place["name"],
                "address": place.get("vicinity", place.get("formatted_address", "")),
                "latitude": place["geometry"]["location"]["lat"],
                "longitude": place["geometry"]["location"]["lng"],
                "rating": place.get("rating"),
                "user_ratings_total": place.get("user_ratings_total"),
                "price_level": place.get("price_level"),
                "types": place.get("types", []),
                "opening_hours": place.get("opening_hours"),
                "photos": []
            }

            # Add photo references
            if place.get("photos"):
                formatted_place["photos"] = [
                    photo["photo_reference"] for photo in place["photos"][:3]
                ]

            # Calculate distance from search center
            place_location = (
                place["geometry"]["location"]["lat"],
                place["geometry"]["location"]["lng"]
            )
            distance = self._calculate_distance(search_location, place_location)
            formatted_place["distance_meters"] = distance

            formatted_places.append(formatted_place)

            # Stop if we have enough results
            if len(formatted_places) >= max_results:
                break

        # Sort by rating and distance
        formatted_places.sort(
            key=lambda x: (-(x.get("rating") or 0), x.get("distance_meters", float("inf")))
        )

        return formatted_places[:max_results]

    def _format_place_details(self, place: Dict) -> Dict[str, Any]:
        """Format detailed place information."""
        formatted = {
            "place_id": place["place_id"],
            "name": place["name"],
            "address": place.get("formatted_address", ""),
            "latitude": place["geometry"]["location"]["lat"],
            "longitude": place["geometry"]["location"]["lng"],
            "rating": place.get("rating"),
            "user_ratings_total": place.get("user_ratings_total"),
            "price_level": place.get("price_level"),
            "types": place.get("types", []),
            "phone_number": place.get("formatted_phone_number"),
            "website": place.get("website"),
            "opening_hours": place.get("opening_hours"),
            "photos": [],
            "reviews": []
        }

        # Add photo references
        if place.get("photos"):
            formatted["photos"] = [
                photo["photo_reference"] for photo in place["photos"][:5]
            ]

        # Add reviews
        if place.get("reviews"):
            formatted["reviews"] = [
                {
                    "author_name": review["author_name"],
                    "rating": review["rating"],
                    "text": review["text"],
                    "time": review["time"]
                }
                for review in place["reviews"][:3]
            ]

        return formatted

    def _calculate_distance(self, point1: tuple, point2: tuple) -> int:
        """Calculate distance between two points in meters using Haversine formula."""
        import math

        lat1, lon1 = point1
        lat2, lon2 = point2

        # Convert to radians
        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))

        # Earth's radius in meters
        r = 6371000

        return int(c * r)


# Global Google Places service instance
google_places_service = GooglePlacesService()