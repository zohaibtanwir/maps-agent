"""
Google Maps API service for the Maps Chatbot.
Handles integration with Google Maps Directions, Distance Matrix, and Places APIs.
"""

import time
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone
import json

import googlemaps
import httpx
from googlemaps.exceptions import ApiError, TransportError, Timeout

from core.config import settings
from core.exceptions import GoogleMapsError, ValidationError
from core.logging import get_logger


logger = get_logger(__name__)


class GoogleMapsService:
    """
    Service for interacting with Google Maps APIs.
    Provides methods for directions, distance calculations, and geocoding.
    """

    def __init__(self):
        """Initialize Google Maps client."""
        try:
            self.client = googlemaps.Client(key=settings.google_maps_api_key)
            logger.info("Google Maps client initialized successfully")
        except Exception as e:
            logger.error("Failed to initialize Google Maps client", error=str(e))
            raise GoogleMapsError(f"Failed to initialize Google Maps client: {str(e)}")

    async def get_directions(
        self,
        origin: str,
        destination: str,
        mode: str = "driving",
        departure_time: Optional[datetime] = None,
        alternatives: bool = False,
        avoid: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Get directions between two locations.

        Args:
            origin: Starting location (address or coordinates)
            destination: Destination location (address or coordinates)
            mode: Transportation mode (driving, walking, transit, cycling)
            departure_time: Departure time for traffic calculations
            alternatives: Whether to include alternative routes
            avoid: Features to avoid (tolls, highways, ferries)

        Returns:
            Directions response with routes and instructions

        Raises:
            GoogleMapsError: If the API call fails
            ValidationError: If the parameters are invalid
        """
        try:
            # Validate mode
            valid_modes = ["driving", "walking", "transit", "cycling"]
            if mode not in valid_modes:
                raise ValidationError(f"Invalid mode: {mode}. Must be one of {valid_modes}")

            # Prepare request parameters
            params = {
                "origin": origin,
                "destination": destination,
                "mode": mode,
                "alternatives": alternatives,
                "optimize_waypoints": True,
                "language": "en"
            }

            # Add departure time if provided
            if departure_time:
                params["departure_time"] = departure_time

            # Add avoid parameters
            if avoid:
                valid_avoid = ["tolls", "highways", "ferries", "indoor"]
                invalid_avoid = [a for a in avoid if a not in valid_avoid]
                if invalid_avoid:
                    raise ValidationError(f"Invalid avoid parameters: {invalid_avoid}")
                params["avoid"] = "|".join(avoid)

            logger.info(
                "Getting directions from Google Maps",
                origin=origin,
                destination=destination,
                mode=mode
            )

            start_time = time.time()

            # Make API call
            result = self.client.directions(**params)

            duration = time.time() - start_time
            logger.info(
                "Directions request completed",
                duration_ms=round(duration * 1000, 2),
                num_routes=len(result) if result else 0
            )

            if not result:
                raise GoogleMapsError("No routes found between the specified locations")

            return self._format_directions_response(result, mode)

        except ApiError as e:
            logger.error("Google Maps API error", error=str(e), status=getattr(e, 'status', None))
            raise GoogleMapsError(f"Google Maps API error: {str(e)}", api_endpoint="directions")

        except (TransportError, Timeout) as e:
            logger.error("Google Maps transport/timeout error", error=str(e))
            raise GoogleMapsError(f"Google Maps connection error: {str(e)}", api_endpoint="directions")

        except Exception as e:
            logger.error("Unexpected error in directions request", error=str(e))
            raise GoogleMapsError(f"Unexpected error: {str(e)}", api_endpoint="directions")

    async def calculate_distance_matrix(
        self,
        origins: List[str],
        destinations: List[str],
        mode: str = "driving",
        departure_time: Optional[datetime] = None,
        traffic_model: str = "best_guess"
    ) -> Dict[str, Any]:
        """
        Calculate distance and time matrix between multiple origins and destinations.

        Args:
            origins: List of origin locations
            destinations: List of destination locations
            mode: Transportation mode
            departure_time: Departure time for traffic calculations
            traffic_model: Traffic model (best_guess, pessimistic, optimistic)

        Returns:
            Distance matrix response

        Raises:
            GoogleMapsError: If the API call fails
        """
        try:
            # Validate inputs
            if not origins or not destinations:
                raise ValidationError("Origins and destinations cannot be empty")

            if len(origins) > 25 or len(destinations) > 25:
                raise ValidationError("Maximum 25 origins and 25 destinations allowed")

            params = {
                "origins": origins,
                "destinations": destinations,
                "mode": mode,
                "language": "en",
                "units": "metric"
            }

            # Add traffic-related parameters for driving mode
            if mode == "driving":
                params["traffic_model"] = traffic_model
                if departure_time:
                    params["departure_time"] = departure_time

            logger.info(
                "Calculating distance matrix",
                num_origins=len(origins),
                num_destinations=len(destinations),
                mode=mode
            )

            start_time = time.time()
            result = self.client.distance_matrix(**params)
            duration = time.time() - start_time

            logger.info(
                "Distance matrix calculation completed",
                duration_ms=round(duration * 1000, 2)
            )

            return self._format_distance_matrix_response(result, mode)

        except ApiError as e:
            logger.error("Google Maps API error in distance matrix", error=str(e))
            raise GoogleMapsError(f"Distance matrix API error: {str(e)}", api_endpoint="distance_matrix")

        except Exception as e:
            logger.error("Unexpected error in distance matrix", error=str(e))
            raise GoogleMapsError(f"Unexpected error: {str(e)}", api_endpoint="distance_matrix")

    async def geocode_location(self, address: str) -> Dict[str, Any]:
        """
        Geocode an address to get coordinates and formatted location info.

        Args:
            address: Address string to geocode

        Returns:
            Geocoding result with coordinates and place information

        Raises:
            GoogleMapsError: If geocoding fails
        """
        try:
            logger.info("Geocoding address", address=address)

            start_time = time.time()
            result = self.client.geocode(address)
            duration = time.time() - start_time

            logger.info(
                "Geocoding completed",
                duration_ms=round(duration * 1000, 2),
                num_results=len(result)
            )

            if not result:
                raise GoogleMapsError(f"No geocoding results found for address: {address}")

            return self._format_geocoding_response(result[0])

        except ApiError as e:
            logger.error("Geocoding API error", error=str(e))
            raise GoogleMapsError(f"Geocoding API error: {str(e)}", api_endpoint="geocoding")

        except Exception as e:
            logger.error("Unexpected error in geocoding", error=str(e))
            raise GoogleMapsError(f"Unexpected error: {str(e)}", api_endpoint="geocoding")

    async def reverse_geocode(self, latitude: float, longitude: float) -> Dict[str, Any]:
        """
        Reverse geocode coordinates to get address information.

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate

        Returns:
            Reverse geocoding result with address information

        Raises:
            GoogleMapsError: If reverse geocoding fails
        """
        try:
            logger.info("Reverse geocoding coordinates", lat=latitude, lng=longitude)

            start_time = time.time()
            result = self.client.reverse_geocode((latitude, longitude))
            duration = time.time() - start_time

            logger.info(
                "Reverse geocoding completed",
                duration_ms=round(duration * 1000, 2),
                num_results=len(result)
            )

            if not result:
                raise GoogleMapsError(f"No reverse geocoding results found for coordinates: {latitude}, {longitude}")

            return self._format_geocoding_response(result[0])

        except ApiError as e:
            logger.error("Reverse geocoding API error", error=str(e))
            raise GoogleMapsError(f"Reverse geocoding API error: {str(e)}", api_endpoint="reverse_geocoding")

        except Exception as e:
            logger.error("Unexpected error in reverse geocoding", error=str(e))
            raise GoogleMapsError(f"Unexpected error: {str(e)}", api_endpoint="reverse_geocoding")

    def _format_directions_response(self, result: List[Dict], mode: str) -> Dict[str, Any]:
        """Format Google Maps directions response."""
        routes = []

        for route in result:
            leg = route["legs"][0]  # Assuming single leg route

            formatted_route = {
                "distance_meters": leg["distance"]["value"],
                "duration_seconds": leg["duration"]["value"],
                "duration_in_traffic_seconds": leg.get("duration_in_traffic", {}).get("value"),
                "polyline": route["overview_polyline"]["points"],
                "summary": route["summary"],
                "warnings": route.get("warnings", []),
                "steps": []
            }

            # Format turn-by-turn steps
            for step in leg["steps"]:
                formatted_step = {
                    "instruction": step["html_instructions"],
                    "distance_meters": step["distance"]["value"],
                    "duration_seconds": step["duration"]["value"],
                    "polyline": step["polyline"]["points"]
                }
                formatted_route["steps"].append(formatted_step)

            routes.append(formatted_route)

        return {
            "origin": self._format_location_info(result[0]["legs"][0]["start_location"], result[0]["legs"][0]["start_address"]),
            "destination": self._format_location_info(result[0]["legs"][0]["end_location"], result[0]["legs"][0]["end_address"]),
            "routes": routes,
            "transport_mode": mode
        }

    def _format_distance_matrix_response(self, result: Dict, mode: str) -> Dict[str, Any]:
        """Format Google Maps distance matrix response."""
        matrix_results = []

        for i, origin_results in enumerate(result["rows"]):
            row_results = []
            for j, element in enumerate(origin_results["elements"]):
                if element["status"] == "OK":
                    row_result = {
                        "origin": result["origin_addresses"][i],
                        "destination": result["destination_addresses"][j],
                        "distance_meters": element["distance"]["value"],
                        "duration_seconds": element["duration"]["value"],
                        "duration_in_traffic_seconds": element.get("duration_in_traffic", {}).get("value"),
                        "status": "OK"
                    }
                else:
                    row_result = {
                        "origin": result["origin_addresses"][i],
                        "destination": result["destination_addresses"][j],
                        "distance_meters": None,
                        "duration_seconds": None,
                        "duration_in_traffic_seconds": None,
                        "status": element["status"]
                    }
                row_results.append(row_result)
            matrix_results.append(row_results)

        return {
            "transport_mode": mode,
            "results": matrix_results
        }

    def _format_geocoding_response(self, result: Dict) -> Dict[str, Any]:
        """Format geocoding response."""
        location = result["geometry"]["location"]

        return {
            "address": result["formatted_address"],
            "latitude": location["lat"],
            "longitude": location["lng"],
            "place_id": result.get("place_id"),
            "types": result.get("types", [])
        }

    def _format_location_info(self, location: Dict, address: str) -> Dict[str, Any]:
        """Format location information."""
        return {
            "address": address,
            "latitude": location["lat"],
            "longitude": location["lng"]
        }


# Global Google Maps service instance
google_maps_service = GoogleMapsService()