"""
Request models for the Maps Chatbot API.
Defines Pydantic models for all incoming API requests and validation.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, validator


class TransportMode(str, Enum):
    """Transportation modes for routing and calculations."""
    driving = "driving"
    walking = "walking"
    transit = "transit"
    cycling = "cycling"


class PlaceCategory(str, Enum):
    """Categories for place search."""
    restaurant = "restaurant"
    cafe = "cafe"
    coffee = "coffee"
    gas_station = "gas_station"
    pharmacy = "pharmacy"
    hospital = "hospital"
    bank = "bank"
    atm = "atm"
    shopping_mall = "shopping_mall"
    hotel = "hotel"
    tourist_attraction = "tourist_attraction"


class ChatMessageRequest(BaseModel):
    """Request model for chat messages."""
    message: str = Field(..., min_length=1, max_length=2000, description="User message")
    session_id: Optional[str] = Field(None, description="Chat session ID")
    user_id: Optional[str] = Field(None, description="User ID")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")

    @validator("message")
    def validate_message(cls, v):
        """Validate message content."""
        if not v.strip():
            raise ValueError("Message cannot be empty or only whitespace")
        return v.strip()


class DirectionsRequest(BaseModel):
    """Request model for getting directions."""
    origin: str = Field(..., min_length=1, description="Starting location")
    destination: str = Field(..., min_length=1, description="Destination location")
    mode: TransportMode = Field(default=TransportMode.driving, description="Transportation mode")
    departure_time: Optional[datetime] = Field(None, description="Departure time (ISO format)")
    alternatives: bool = Field(default=False, description="Include alternative routes")
    avoid: Optional[List[str]] = Field(default=[], description="Features to avoid (tolls, highways, ferries)")

    @validator("origin", "destination")
    def validate_locations(cls, v):
        """Validate location strings."""
        if not v.strip():
            raise ValueError("Location cannot be empty")
        return v.strip()


class DistanceRequest(BaseModel):
    """Request model for distance calculations."""
    origins: List[str] = Field(..., min_items=1, description="Origin locations")
    destinations: List[str] = Field(..., min_items=1, description="Destination locations")
    mode: TransportMode = Field(default=TransportMode.driving, description="Transportation mode")
    departure_time: Optional[datetime] = Field(None, description="Departure time")
    traffic_model: Optional[str] = Field(default="best_guess", description="Traffic model")

    @validator("origins", "destinations")
    def validate_location_lists(cls, v):
        """Validate location lists."""
        if not v:
            raise ValueError("At least one location required")
        return [loc.strip() for loc in v if loc.strip()]


class DepartureTimeRequest(BaseModel):
    """Request model for departure time calculations."""
    origin: str = Field(..., min_length=1, description="Starting location")
    destination: str = Field(..., min_length=1, description="Destination location")
    arrival_time: datetime = Field(..., description="Desired arrival time")
    mode: TransportMode = Field(default=TransportMode.driving, description="Transportation mode")
    buffer_minutes: int = Field(default=10, ge=0, le=60, description="Buffer time in minutes")

    @validator("arrival_time")
    def validate_arrival_time(cls, v):
        """Validate arrival time is in the future."""
        if v <= datetime.utcnow():
            raise ValueError("Arrival time must be in the future")
        return v


class PlacesSearchRequest(BaseModel):
    """Request model for searching nearby places."""
    location: str = Field(..., min_length=1, description="Search location")
    category: PlaceCategory = Field(..., description="Place category")
    cuisine: Optional[str] = Field(None, description="Cuisine type for restaurants")
    radius: int = Field(default=5000, ge=100, le=50000, description="Search radius in meters")
    min_rating: Optional[float] = Field(None, ge=1.0, le=5.0, description="Minimum rating filter")
    max_results: int = Field(default=20, ge=1, le=60, description="Maximum number of results")
    open_now: bool = Field(default=False, description="Only show currently open places")
    price_level: Optional[List[int]] = Field(None, description="Price levels (1-4)")

    @validator("price_level")
    def validate_price_level(cls, v):
        """Validate price level values."""
        if v is not None:
            for level in v:
                if level not in [1, 2, 3, 4]:
                    raise ValueError("Price level must be between 1 and 4")
        return v


class TransportationCostRequest(BaseModel):
    """Request model for transportation cost comparison."""
    origin: str = Field(..., min_length=1, description="Starting location")
    destination: str = Field(..., min_length=1, description="Destination location")
    include_parking: bool = Field(default=True, description="Include parking costs for driving")
    include_rideshare: bool = Field(default=True, description="Include rideshare cost estimates")
    include_public_transit: bool = Field(default=True, description="Include public transit costs")
    departure_time: Optional[datetime] = Field(None, description="Departure time for pricing")

    class Config:
        """Pydantic configuration."""
        schema_extra = {
            "example": {
                "origin": "123 Main St, Boston, MA",
                "destination": "456 Oak Ave, Cambridge, MA",
                "include_parking": True,
                "include_rideshare": True,
                "include_public_transit": True,
                "departure_time": "2024-01-15T14:30:00Z"
            }
        }


class HealthCheckRequest(BaseModel):
    """Request model for health checks."""
    include_external_services: bool = Field(default=False, description="Check external API status")
    check_database: bool = Field(default=False, description="Check database connectivity")


class UserPreferencesRequest(BaseModel):
    """Request model for user preferences."""
    default_transport_mode: TransportMode = Field(default=TransportMode.driving)
    home_address: Optional[str] = Field(None, description="User's home address")
    work_address: Optional[str] = Field(None, description="User's work address")
    preferred_cuisine_types: List[str] = Field(default=[], description="Preferred cuisine types")
    avoid_tolls: bool = Field(default=False, description="Avoid toll roads by default")
    avoid_highways: bool = Field(default=False, description="Avoid highways by default")
    max_walking_distance: int = Field(default=1000, ge=100, le=5000, description="Max walking distance in meters")

    class Config:
        """Pydantic configuration."""
        schema_extra = {
            "example": {
                "default_transport_mode": "driving",
                "home_address": "123 Main St, Boston, MA",
                "work_address": "456 Business Blvd, Cambridge, MA",
                "preferred_cuisine_types": ["italian", "mexican", "asian"],
                "avoid_tolls": False,
                "avoid_highways": False,
                "max_walking_distance": 1000
            }
        }