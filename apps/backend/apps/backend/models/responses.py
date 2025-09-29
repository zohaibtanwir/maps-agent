"""
Response models for the Maps Chatbot API.
Defines Pydantic models for all API responses and data structures.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from enum import Enum

from pydantic import BaseModel, Field


class ServiceStatus(str, Enum):
    """Service status enumeration."""
    healthy = "healthy"
    degraded = "degraded"
    unhealthy = "unhealthy"


class MessageType(str, Enum):
    """Chat message types."""
    text = "text"
    tool_result = "tool_result"
    error = "error"
    system = "system"


class BaseResponse(BaseModel):
    """Base response model with common fields."""
    success: bool = Field(..., description="Request success status")
    message: Optional[str] = Field(None, description="Response message")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")


class ErrorResponse(BaseResponse):
    """Error response model."""
    success: bool = Field(default=False)
    error_code: str = Field(..., description="Error code")
    details: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Error details")


class HealthCheckResponse(BaseResponse):
    """Health check response model."""
    service_status: ServiceStatus = Field(..., description="Overall service status")
    version: str = Field(..., description="Application version")
    uptime_seconds: float = Field(..., description="Service uptime in seconds")
    checks: Dict[str, ServiceStatus] = Field(default_factory=dict, description="Individual service checks")


class LocationInfo(BaseModel):
    """Location information model."""
    address: str = Field(..., description="Formatted address")
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")
    place_id: Optional[str] = Field(None, description="Google Places ID")


class RouteStep(BaseModel):
    """Individual route step model."""
    instruction: str = Field(..., description="Turn-by-turn instruction")
    distance_meters: int = Field(..., description="Step distance in meters")
    duration_seconds: int = Field(..., description="Step duration in seconds")
    polyline: Optional[str] = Field(None, description="Encoded polyline for step")


class Route(BaseModel):
    """Route information model."""
    distance_meters: int = Field(..., description="Total route distance in meters")
    duration_seconds: int = Field(..., description="Total route duration in seconds")
    duration_in_traffic_seconds: Optional[int] = Field(None, description="Duration with traffic")
    polyline: str = Field(..., description="Encoded polyline for entire route")
    steps: List[RouteStep] = Field(default=[], description="Turn-by-turn steps")
    summary: str = Field(..., description="Route summary")
    warnings: List[str] = Field(default=[], description="Route warnings")


class DirectionsResponse(BaseResponse):
    """Directions response model."""
    origin: LocationInfo = Field(..., description="Origin location")
    destination: LocationInfo = Field(..., description="Destination location")
    routes: List[Route] = Field(..., description="Available routes")
    transport_mode: str = Field(..., description="Transportation mode used")


class DistanceInfo(BaseModel):
    """Distance calculation result."""
    origin: str = Field(..., description="Origin location")
    destination: str = Field(..., description="Destination location")
    distance_meters: int = Field(..., description="Distance in meters")
    duration_seconds: int = Field(..., description="Duration in seconds")
    duration_in_traffic_seconds: Optional[int] = Field(None, description="Duration with traffic")
    status: str = Field(..., description="Calculation status")


class DistanceResponse(BaseResponse):
    """Distance calculation response model."""
    transport_mode: str = Field(..., description="Transportation mode used")
    results: List[List[DistanceInfo]] = Field(..., description="Distance matrix results")


class DepartureTimeResponse(BaseResponse):
    """Departure time calculation response model."""
    origin: LocationInfo = Field(..., description="Origin location")
    destination: LocationInfo = Field(..., description="Destination location")
    arrival_time: datetime = Field(..., description="Requested arrival time")
    recommended_departure_time: datetime = Field(..., description="Recommended departure time")
    travel_duration_seconds: int = Field(..., description="Expected travel duration")
    buffer_minutes: int = Field(..., description="Applied buffer time")
    transport_mode: str = Field(..., description="Transportation mode")


class PlaceInfo(BaseModel):
    """Place information model."""
    place_id: str = Field(..., description="Google Places ID")
    name: str = Field(..., description="Place name")
    address: str = Field(..., description="Formatted address")
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")
    rating: Optional[float] = Field(None, description="Place rating (1-5)")
    user_ratings_total: Optional[int] = Field(None, description="Number of ratings")
    price_level: Optional[int] = Field(None, description="Price level (1-4)")
    types: List[str] = Field(default=[], description="Place types")
    phone_number: Optional[str] = Field(None, description="Phone number")
    website: Optional[str] = Field(None, description="Website URL")
    opening_hours: Optional[Dict[str, Any]] = Field(None, description="Opening hours information")
    photos: List[str] = Field(default=[], description="Photo reference URLs")
    distance_meters: Optional[int] = Field(None, description="Distance from search center")


class PlacesSearchResponse(BaseResponse):
    """Places search response model."""
    search_location: LocationInfo = Field(..., description="Search center location")
    category: str = Field(..., description="Search category")
    radius_meters: int = Field(..., description="Search radius")
    places: List[PlaceInfo] = Field(..., description="Found places")
    total_results: int = Field(..., description="Total number of results")


class TransportationOption(BaseModel):
    """Transportation option with cost information."""
    mode: str = Field(..., description="Transportation mode")
    duration_seconds: int = Field(..., description="Travel duration")
    distance_meters: Optional[int] = Field(None, description="Travel distance")
    cost_usd: Optional[float] = Field(None, description="Estimated cost in USD")
    cost_breakdown: Dict[str, float] = Field(default_factory=dict, description="Cost breakdown")
    additional_info: Dict[str, Any] = Field(default_factory=dict, description="Additional details")


class TransportationCostResponse(BaseResponse):
    """Transportation cost comparison response model."""
    origin: LocationInfo = Field(..., description="Origin location")
    destination: LocationInfo = Field(..., description="Destination location")
    departure_time: Optional[datetime] = Field(None, description="Departure time used")
    options: List[TransportationOption] = Field(..., description="Transportation options")
    recommendations: List[str] = Field(default=[], description="Recommendations")


class ChatMessage(BaseModel):
    """Chat message model."""
    id: str = Field(..., description="Message ID")
    type: MessageType = Field(..., description="Message type")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(..., description="Message timestamp")
    user_id: Optional[str] = Field(None, description="User ID")
    session_id: str = Field(..., description="Session ID")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Message metadata")


class ChatResponse(BaseResponse):
    """Chat interaction response model."""
    message: ChatMessage = Field(..., description="Response message")
    tool_calls: List[Dict[str, Any]] = Field(default=[], description="Tool calls made")
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")
    tokens_used: Optional[int] = Field(None, description="Tokens consumed")


class WebSocketMessage(BaseModel):
    """WebSocket message model."""
    type: str = Field(..., description="Message type")
    data: Dict[str, Any] = Field(..., description="Message data")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")


class SessionInfo(BaseModel):
    """Chat session information."""
    session_id: str = Field(..., description="Session ID")
    user_id: Optional[str] = Field(None, description="User ID")
    created_at: datetime = Field(..., description="Session creation time")
    last_activity: datetime = Field(..., description="Last activity time")
    message_count: int = Field(..., description="Number of messages in session")
    status: str = Field(..., description="Session status")


class UserPreferences(BaseModel):
    """User preferences model."""
    user_id: str = Field(..., description="User ID")
    default_transport_mode: str = Field(..., description="Default transportation mode")
    home_address: Optional[str] = Field(None, description="Home address")
    work_address: Optional[str] = Field(None, description="Work address")
    preferred_cuisine_types: List[str] = Field(default=[], description="Preferred cuisines")
    avoid_tolls: bool = Field(default=False, description="Avoid tolls preference")
    avoid_highways: bool = Field(default=False, description="Avoid highways preference")
    max_walking_distance: int = Field(default=1000, description="Max walking distance")
    updated_at: datetime = Field(..., description="Last update time")


class ToolResult(BaseModel):
    """Tool execution result model."""
    tool_name: str = Field(..., description="Name of the executed tool")
    success: bool = Field(..., description="Execution success status")
    result: Optional[Dict[str, Any]] = Field(None, description="Tool result data")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    execution_time_ms: float = Field(..., description="Execution time in milliseconds")
    parameters: Dict[str, Any] = Field(..., description="Parameters used")