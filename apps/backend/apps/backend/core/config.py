"""
Configuration management for the Maps Chatbot backend.
Handles environment variables, settings validation, and configuration loading.
"""

from typing import List, Optional
from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings and configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Environment Configuration
    environment: str = Field(default="development", description="Environment: development, staging, production")
    debug: bool = Field(default=True, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Logging level")

    # API Configuration
    api_host: str = Field(default="0.0.0.0", description="API host address")
    api_port: int = Field(default=8000, description="API port")
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:3001"],
        description="Allowed CORS origins"
    )

    # Anthropic Claude API
    anthropic_api_key: str = Field(description="Anthropic API key")
    claude_model: str = Field(
        default="claude-sonnet-4-20250514",
        description="Claude model identifier"
    )
    claude_max_tokens: int = Field(default=4000, description="Maximum tokens for Claude responses")

    # Google Maps API
    google_maps_api_key: str = Field(description="Google Maps API key")

    # Database Configuration
    database_url: str = Field(description="Database connection URL")
    database_pool_size: int = Field(default=10, description="Database connection pool size")
    database_max_overflow: int = Field(default=20, description="Database max overflow connections")

    # Redis Configuration
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis connection URL")

    # Security
    secret_key: str = Field(description="Secret key for application security")
    jwt_secret_key: str = Field(description="JWT signing secret key")
    jwt_algorithm: str = Field(default="HS256", description="JWT signing algorithm")
    jwt_access_token_expire_minutes: int = Field(
        default=1440,
        description="JWT access token expiration time in minutes"
    )

    # Rate Limiting
    rate_limit_requests_per_minute: int = Field(
        default=60,
        description="Rate limit: requests per minute per user"
    )
    rate_limit_burst: int = Field(default=10, description="Rate limit burst allowance")

    # External API Rate Limits
    google_maps_requests_per_second: int = Field(
        default=50,
        description="Google Maps API requests per second limit"
    )
    anthropic_requests_per_minute: int = Field(
        default=50,
        description="Anthropic API requests per minute limit"
    )

    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @validator("environment")
    def validate_environment(cls, v):
        """Validate environment value."""
        allowed_environments = ["development", "staging", "production"]
        if v not in allowed_environments:
            raise ValueError(f"Environment must be one of: {allowed_environments}")
        return v

    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate log level value."""
        allowed_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in allowed_levels:
            raise ValueError(f"Log level must be one of: {allowed_levels}")
        return v.upper()

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == "development"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"


def get_settings() -> Settings:
    """Get application settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()