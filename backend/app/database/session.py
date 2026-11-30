"""
AgriGuard AI — Database Session (SQLAlchemy async + Supabase)
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings
import os

# Use DATABASE_URL from env or fallback to SQLite for dev without Supabase password
DATABASE_URL = settings.DATABASE_URL or "sqlite+aiosqlite:///./agriguard.db"

engine = create_async_engine(
    DATABASE_URL,
    echo=settings.APP_DEBUG,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Create all tables on startup."""
    async with engine.begin() as conn:
        from app.database import models  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)
