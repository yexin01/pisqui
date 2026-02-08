"""
Database configuration and session management.
Supports SQLite (development & Vercel) and PostgreSQL (optional).
"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from typing import AsyncGenerator
from app.config import settings

# Determine if we're using PostgreSQL (production) or SQLite (development)
is_postgres = "postgresql" in settings.DATABASE_URL

# Create async engine with production-ready connection pooling
engine_kwargs = {
    "echo": settings.DEBUG,
    "future": True,
}

# Add connection pooling for PostgreSQL (production)
if is_postgres:
    engine_kwargs.update({
        "pool_size": 20,          # Number of permanent connections
        "max_overflow": 10,        # Additional connections when pool exhausted
        "pool_pre_ping": True,     # Verify connections before using
        "pool_recycle": 3600,      # Recycle connections every hour
    })

engine = create_async_engine(
    settings.DATABASE_URL,
    **engine_kwargs
)

# Session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency to get database session."""
    async with async_session_maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Initialize database tables and apply lightweight migrations."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        # Lightweight column migrations for SQLite (idempotent)
        if not is_postgres:
            for col, col_type in [
                ("current_stage", "VARCHAR(50)"),
                ("stage_detail", "JSON"),
            ]:
                try:
                    await conn.execute(
                        __import__("sqlalchemy").text(
                            f"ALTER TABLE analyses ADD COLUMN {col} {col_type}"
                        )
                    )
                except Exception:
                    pass  # Column already exists
