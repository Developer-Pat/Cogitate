"""
Application dependency injection.

Provides reusable dependencies for FastAPI route handlers.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_db_session, get_documents_session


def get_app_settings() -> Settings:
    """
    Dependency to get application settings.

    Returns:
        Settings: Application settings instance
    """
    return get_settings()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency to get database session for main app.

    Delegates to get_db_session() from database module.

    Yields:
        AsyncSession: Database session
    """
    async for session in get_db_session():
        yield session


async def get_documents_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency to get database session for documents.

    Delegates to get_documents_session() from database module.

    Yields:
        AsyncSession: Documents database session
    """
    async for session in get_documents_session():
        yield session
