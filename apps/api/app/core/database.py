from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from .config import settings

# Use aiosqlite for local dev, asyncpg for postgres in production
engine = create_async_engine(settings.database_url, echo=False, future=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


@asynccontextmanager
async def task_session():
    """Fresh engine + session for Celery tasks.

    Each Celery task wraps its async body in asyncio.run(), which creates a
    new event loop per invocation. The global engine above pools asyncpg
    connections bound to a previous (now closed) loop, so reusing it raises
    InterfaceError: another operation is in progress. A per-task engine with
    explicit dispose() avoids that entirely; the request path keeps the
    global engine (uvicorn runs a single loop).
    """
    task_engine = create_async_engine(settings.database_url, echo=False, future=True)
    maker = async_sessionmaker(task_engine, expire_on_commit=False, class_=AsyncSession)
    try:
        async with maker() as session:
            yield session
    finally:
        await task_engine.dispose()


async def init_db():
    async with engine.begin() as conn:
        # Ensure pgvector extension exists on PostgreSQL before creating tables with VECTOR type
        if "postgresql" in settings.database_url:
            try:
                from sqlalchemy import text
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            except Exception as e:
                # Log but don't fail - fallback to TEXT handling
                import logging
                logging.getLogger(__name__).warning(f"Could not create vector extension: {e}")
        await conn.run_sync(Base.metadata.create_all)
