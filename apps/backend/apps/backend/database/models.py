"""
Database models for the Maps Chatbot.
Defines all database tables including chat history, user preferences, and spatial data.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Float, DateTime, ForeignKey,
    Index, JSON, Enum as SQLEnum, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry
import enum

from .base import BaseModel, BaseModelWithSoftDelete


class MessageType(str, enum.Enum):
    """Enum for message types."""
    user = "user"
    assistant = "assistant"
    system = "system"
    tool_result = "tool_result"
    error = "error"


class SessionStatus(str, enum.Enum):
    """Enum for session status."""
    active = "active"
    completed = "completed"
    timeout = "timeout"
    error = "error"


class TransportMode(str, enum.Enum):
    """Enum for transportation modes."""
    driving = "driving"
    walking = "walking"
    transit = "transit"
    cycling = "cycling"


class User(BaseModel):
    """User model for storing user information and preferences."""

    __tablename__ = "users"

    # User identification (optional - for authenticated users)
    user_id = Column(String(255), unique=True, nullable=True, doc="External user ID")
    email = Column(String(255), unique=True, nullable=True, doc="User email")
    name = Column(String(255), nullable=True, doc="User display name")

    # User preferences
    default_transport_mode = Column(
        SQLEnum(TransportMode),
        default=TransportMode.driving,
        nullable=False,
        doc="Default transportation mode"
    )

    # Location preferences
    home_address = Column(String(500), nullable=True, doc="User's home address")
    home_location = Column(
        Geometry('POINT', srid=4326),
        nullable=True,
        doc="User's home coordinates"
    )

    work_address = Column(String(500), nullable=True, doc="User's work address")
    work_location = Column(
        Geometry('POINT', srid=4326),
        nullable=True,
        doc="User's work coordinates"
    )

    # Travel preferences
    avoid_tolls = Column(Boolean, default=False, doc="Avoid toll roads")
    avoid_highways = Column(Boolean, default=False, doc="Avoid highways")
    max_walking_distance = Column(Integer, default=1000, doc="Max walking distance in meters")

    # Food preferences
    preferred_cuisines = Column(JSON, default=list, doc="List of preferred cuisine types")
    dietary_restrictions = Column(JSON, default=list, doc="List of dietary restrictions")

    # Usage statistics
    total_sessions = Column(Integer, default=0, doc="Total number of chat sessions")
    total_messages = Column(Integer, default=0, doc="Total number of messages")
    last_activity = Column(DateTime(timezone=True), nullable=True, doc="Last activity timestamp")

    # Relationships
    sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")
    cached_responses = relationship("CachedResponse", back_populates="user", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index('ix_users_user_id', user_id),
        Index('ix_users_email', email),
        Index('ix_users_last_activity', last_activity),
    )


class ChatSession(BaseModelWithSoftDelete):
    """Chat session model for grouping related messages."""

    __tablename__ = "chat_sessions"

    # Session identification
    session_id = Column(String(255), unique=True, nullable=False, doc="External session ID")

    # User association (optional)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, doc="Associated user")

    # Session metadata
    status = Column(
        SQLEnum(SessionStatus),
        default=SessionStatus.active,
        nullable=False,
        doc="Session status"
    )

    # Session context
    initial_location = Column(String(500), nullable=True, doc="Initial user location")
    initial_coordinates = Column(
        Geometry('POINT', srid=4326),
        nullable=True,
        doc="Initial user coordinates"
    )

    # Session statistics
    message_count = Column(Integer, default=0, doc="Number of messages in session")
    tool_calls_count = Column(Integer, default=0, doc="Number of tool calls made")
    last_activity = Column(DateTime(timezone=True), nullable=True, doc="Last activity in session")

    # Session summary
    summary = Column(Text, nullable=True, doc="AI-generated session summary")
    topics = Column(JSON, default=list, doc="List of topics discussed")

    # Relationships
    user = relationship("User", back_populates="sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index('ix_chat_sessions_session_id', session_id),
        Index('ix_chat_sessions_user_id', user_id),
        Index('ix_chat_sessions_status', status),
        Index('ix_chat_sessions_last_activity', last_activity),
    )


class ChatMessage(BaseModel):
    """Chat message model for storing conversation history."""

    __tablename__ = "chat_messages"

    # Message identification
    message_id = Column(String(255), unique=True, nullable=False, doc="External message ID")

    # Session association
    session_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.id"), nullable=False, doc="Chat session")

    # Message content
    type = Column(SQLEnum(MessageType), nullable=False, doc="Message type")
    content = Column(Text, nullable=False, doc="Message content")
    raw_content = Column(JSON, nullable=True, doc="Raw message data from Claude")

    # Message metadata
    sequence_number = Column(Integer, nullable=False, doc="Message order in session")
    processing_time_ms = Column(Float, nullable=True, doc="Processing time in milliseconds")
    tokens_used = Column(Integer, nullable=True, doc="Tokens consumed for this message")

    # Tool calling information
    tool_calls = Column(JSON, default=list, doc="Tool calls made during message processing")
    tool_results = Column(JSON, default=list, doc="Results from tool executions")

    # Error information
    error_code = Column(String(100), nullable=True, doc="Error code if message failed")
    error_message = Column(Text, nullable=True, doc="Error message if processing failed")

    # User context
    user_location = Column(String(500), nullable=True, doc="User location when message was sent")
    user_coordinates = Column(
        Geometry('POINT', srid=4326),
        nullable=True,
        doc="User coordinates when message was sent"
    )

    # Relationships
    session = relationship("ChatSession", back_populates="messages")

    # Indexes
    __table_args__ = (
        Index('ix_chat_messages_message_id', message_id),
        Index('ix_chat_messages_session_id', session_id),
        Index('ix_chat_messages_type', type),
        Index('ix_chat_messages_sequence', session_id, sequence_number),
        UniqueConstraint('session_id', 'sequence_number', name='uq_session_message_sequence'),
    )


class CachedResponse(BaseModel):
    """Cache for API responses to reduce external API calls."""

    __tablename__ = "cached_responses"

    # Cache key components
    api_name = Column(String(100), nullable=False, doc="API name (google_maps, places, etc.)")
    endpoint = Column(String(200), nullable=False, doc="API endpoint")
    parameters_hash = Column(String(64), nullable=False, doc="Hash of request parameters")

    # Request details
    request_parameters = Column(JSON, nullable=False, doc="Original request parameters")
    request_url = Column(Text, nullable=True, doc="Full request URL")

    # Response data
    response_data = Column(JSON, nullable=False, doc="Cached response data")
    response_status = Column(Integer, nullable=False, doc="HTTP response status")

    # Cache metadata
    expires_at = Column(DateTime(timezone=True), nullable=False, doc="Cache expiration time")
    hit_count = Column(Integer, default=0, doc="Number of times this cache entry was used")
    last_hit = Column(DateTime(timezone=True), nullable=True, doc="Last time cache was accessed")

    # User association (optional, for personalized caching)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, doc="Associated user")

    # Geographic context
    search_location = Column(
        Geometry('POINT', srid=4326),
        nullable=True,
        doc="Geographic location associated with the request"
    )
    search_radius = Column(Integer, nullable=True, doc="Search radius in meters")

    # Relationships
    user = relationship("User", back_populates="cached_responses")

    # Indexes
    __table_args__ = (
        Index('ix_cached_responses_lookup', api_name, endpoint, parameters_hash),
        Index('ix_cached_responses_expires_at', expires_at),
        Index('ix_cached_responses_location', search_location),
        Index('ix_cached_responses_user_id', user_id),
        UniqueConstraint('api_name', 'endpoint', 'parameters_hash', name='uq_cache_key'),
    )


class Place(BaseModel):
    """Place model for storing frequently accessed place information."""

    __tablename__ = "places"

    # Place identification
    place_id = Column(String(255), unique=True, nullable=False, doc="Google Places ID")
    name = Column(String(500), nullable=False, doc="Place name")

    # Location information
    address = Column(String(1000), nullable=False, doc="Formatted address")
    location = Column(Geometry('POINT', srid=4326), nullable=False, doc="Place coordinates")

    # Place details
    place_types = Column(JSON, default=list, doc="Google Places types")
    category = Column(String(100), nullable=True, doc="Primary category")
    subcategory = Column(String(100), nullable=True, doc="Subcategory")

    # Ratings and reviews
    rating = Column(Float, nullable=True, doc="Place rating (1-5)")
    user_ratings_total = Column(Integer, nullable=True, doc="Total number of ratings")
    price_level = Column(Integer, nullable=True, doc="Price level (1-4)")

    # Contact information
    phone_number = Column(String(50), nullable=True, doc="Phone number")
    website = Column(String(500), nullable=True, doc="Website URL")

    # Opening hours (simplified - store as JSON)
    opening_hours = Column(JSON, nullable=True, doc="Opening hours information")
    is_open_24_7 = Column(Boolean, default=False, doc="Open 24/7")

    # Metadata
    last_updated = Column(DateTime(timezone=True), nullable=False, doc="Last update from Google Places")
    access_count = Column(Integer, default=0, doc="Number of times accessed")
    last_accessed = Column(DateTime(timezone=True), nullable=True, doc="Last access timestamp")

    # Search optimization
    search_keywords = Column(Text, nullable=True, doc="Additional search keywords")

    # Indexes for spatial and text searches
    __table_args__ = (
        Index('ix_places_place_id', place_id),
        Index('ix_places_location', location, postgresql_using='gist'),
        Index('ix_places_category', category),
        Index('ix_places_rating', rating),
        Index('ix_places_name', name, postgresql_using='gin', postgresql_ops={'name': 'gin_trgm_ops'}),
    )


class UserFavoritePlace(BaseModel):
    """User's favorite places for quick access."""

    __tablename__ = "user_favorite_places"

    # Associations
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, doc="User")
    place_id = Column(UUID(as_uuid=True), ForeignKey("places.id"), nullable=False, doc="Place")

    # Favorite metadata
    label = Column(String(100), nullable=True, doc="User-defined label")
    notes = Column(Text, nullable=True, doc="User notes about the place")
    visit_count = Column(Integer, default=0, doc="Number of times visited")
    last_visited = Column(DateTime(timezone=True), nullable=True, doc="Last visit timestamp")

    # Relationships
    user = relationship("User", backref="favorite_places")
    place = relationship("Place", backref="favorited_by")

    # Constraints
    __table_args__ = (
        UniqueConstraint('user_id', 'place_id', name='uq_user_favorite_place'),
        Index('ix_user_favorite_places_user_id', user_id),
    )


class SearchHistory(BaseModel):
    """Search history for analytics and personalization."""

    __tablename__ = "search_history"

    # User association (optional)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, doc="Associated user")
    session_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.id"), nullable=True, doc="Chat session")

    # Search details
    search_type = Column(String(100), nullable=False, doc="Type of search (places, directions, etc.)")
    search_query = Column(Text, nullable=False, doc="Search query or parameters")
    search_location = Column(
        Geometry('POINT', srid=4326),
        nullable=True,
        doc="Location context for search"
    )

    # Search parameters
    search_radius = Column(Integer, nullable=True, doc="Search radius in meters")
    transport_mode = Column(SQLEnum(TransportMode), nullable=True, doc="Transportation mode")
    filters_applied = Column(JSON, default=dict, doc="Filters applied to search")

    # Results
    results_count = Column(Integer, nullable=False, doc="Number of results returned")
    selected_result_index = Column(Integer, nullable=True, doc="Index of result user selected")
    user_satisfied = Column(Boolean, nullable=True, doc="User satisfaction with results")

    # Relationships
    user = relationship("User", backref="search_history")
    session = relationship("ChatSession", backref="search_history")

    # Indexes
    __table_args__ = (
        Index('ix_search_history_user_id', user_id),
        Index('ix_search_history_search_type', search_type),
        Index('ix_search_history_location', search_location, postgresql_using='gist'),
        Index('ix_search_history_created_at', 'created_at'),
    )