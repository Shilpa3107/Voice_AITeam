"""
Database configuration and session management.
Uses SQLAlchemy with an asynchronous engine to handle concurrent connections efficiently.
"""
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

# Default to Postgres but allow override via environment variables
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost/voice_ai_db")

# Async engine for non-blocking DB operations
engine = create_async_engine(DATABASE_URL, echo=True)

# Session factory for generating new database sessions
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

Base = declarative_base()

async def get_db():
    """Dependency for providing database sessions to API routes."""
    async with AsyncSessionLocal() as session:
        yield session
