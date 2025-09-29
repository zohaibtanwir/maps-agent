"""
Database connection management for the Maps Chatbot.
Handles PostgreSQL with PostGIS extension using SQLAlchemy async.
"""

import asyncio
from typing import AsyncGenerator, Optional
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
    AsyncEngine
)
from sqlalchemy.pool import NullPool
from sqlalchemy import text, event
from sqlalchemy.engine import Engine

from core.config import settings
from core.logging import get_logger
from core.exceptions import DatabaseError, ConfigurationError


logger = get_logger(__name__)


class DatabaseManager:
    """
    Database connection manager for PostgreSQL with PostGIS.
    Manages connection pooling, sessions, and database operations.
    """

    def __init__(self):
        """Initialize database manager."""
        self._engine: Optional[AsyncEngine] = None
        self._session_factory: Optional[async_sessionmaker] = None
        self._initialized = False

    async def initialize(self):
        """Initialize database connection and session factory."""
        if self._initialized:
            logger.warning("Database manager already initialized")
            return

        try:
            # Validate database URL
            if not settings.database_url:
                raise ConfigurationError("Database URL not configured")

            logger.info("Initializing database connection", url=settings.database_url.split('@')[0] + '@***')

            # Create async engine
            self._engine = create_async_engine(
                settings.database_url,
                pool_size=settings.database_pool_size,
                max_overflow=settings.database_max_overflow,
                pool_timeout=30,
                pool_recycle=3600,  # Recycle connections every hour
                echo=settings.debug,  # SQL logging in debug mode
                future=True,
                poolclass=NullPool if settings.environment == "test" else None
            )

            # Create session factory
            self._session_factory = async_sessionmaker(
                bind=self._engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=True,
                autocommit=False
            )

            # Test connection and enable PostGIS
            await self._test_connection()
            await self._enable_postgis()

            self._initialized = True
            logger.info("Database manager initialized successfully")

        except Exception as e:
            logger.error("Failed to initialize database", error=str(e))
            raise DatabaseError(f"Database initialization failed: {str(e)}")

    async def _test_connection(self):
        """Test database connection."""
        try:
            async with self._engine.begin() as conn:
                result = await conn.execute(text("SELECT 1"))
                result.scalar()
                logger.info("Database connection test successful")
        except Exception as e:
            logger.error("Database connection test failed", error=str(e))
            raise DatabaseError(f"Database connection test failed: {str(e)}")

    async def _enable_postgis(self):
        """Enable PostGIS extension if not already enabled."""
        try:
            async with self._engine.begin() as conn:
                # Check if PostGIS is already enabled
                result = await conn.execute(
                    text("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'postgis')")
                )
                postgis_enabled = result.scalar()

                if not postgis_enabled:
                    logger.info("Enabling PostGIS extension")
                    await conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
                    await conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis_topology"))
                    logger.info("PostGIS extension enabled successfully")
                else:
                    logger.info("PostGIS extension already enabled")

        except Exception as e:
            logger.error("Failed to enable PostGIS extension", error=str(e))
            raise DatabaseError(f"PostGIS extension setup failed: {str(e)}")

    async def close(self):
        """Close database connections."""
        if self._engine:
            logger.info("Closing database connections")
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            self._initialized = False
            logger.info("Database connections closed")

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Get database session with automatic cleanup.

        Yields:
            Database session

        Raises:
            DatabaseError: If database is not initialized or session creation fails
        """
        if not self._initialized or not self._session_factory:
            raise DatabaseError("Database not initialized")

        session = self._session_factory()
        try:
            logger.debug("Database session created")
            yield session
        except Exception as e:
            logger.error("Database session error", error=str(e))
            await session.rollback()
            raise DatabaseError(f"Database session error: {str(e)}")
        finally:
            await session.close()
            logger.debug("Database session closed")

    async def execute_query(self, query: str, parameters: dict = None) -> any:
        """
        Execute a raw SQL query.

        Args:
            query: SQL query string
            parameters: Query parameters

        Returns:
            Query result

        Raises:
            DatabaseError: If query execution fails
        """
        if not self._initialized:
            raise DatabaseError("Database not initialized")

        try:
            async with self.get_session() as session:
                result = await session.execute(text(query), parameters or {})
                await session.commit()
                return result
        except Exception as e:
            logger.error("Query execution failed", query=query, error=str(e))
            raise DatabaseError(f"Query execution failed: {str(e)}")

    async def health_check(self) -> dict:
        """
        Perform database health check.

        Returns:
            Health check result
        """
        try:
            if not self._initialized:
                return {"status": "unhealthy", "error": "Database not initialized"}

            async with self.get_session() as session:
                # Test basic connectivity
                result = await session.execute(text("SELECT 1"))
                result.scalar()

                # Test PostGIS functionality
                result = await session.execute(
                    text("SELECT PostGIS_Version()")
                )
                postgis_version = result.scalar()

                # Get connection pool stats
                pool = self._engine.pool
                pool_stats = {
                    "size": pool.size(),
                    "checked_in": pool.checkedin(),
                    "checked_out": pool.checkedout(),
                    "invalid": pool.invalid()
                }

                return {
                    "status": "healthy",
                    "postgis_version": postgis_version,
                    "pool_stats": pool_stats
                }

        except Exception as e:
            logger.error("Database health check failed", error=str(e))
            return {"status": "unhealthy", "error": str(e)}

    @property
    def engine(self) -> AsyncEngine:
        """Get database engine."""
        if not self._engine:
            raise DatabaseError("Database not initialized")
        return self._engine

    @property
    def is_initialized(self) -> bool:
        """Check if database is initialized."""
        return self._initialized


# Global database manager instance
db_manager = DatabaseManager()


# Convenience functions
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session - convenience function."""
    async with db_manager.get_session() as session:
        yield session


async def init_database():
    """Initialize database - convenience function."""
    await db_manager.initialize()


async def close_database():
    """Close database - convenience function."""
    await db_manager.close()