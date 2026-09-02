import asyncio

import pytest

import app.models.entities  # noqa: F401 -- register all models on Base.metadata
from app.core.database import engine, init_db


@pytest.fixture(scope="session", autouse=True)
def bootstrap_database():
    """Create the schema once per test session.

    Mirrors what the app does at startup (lifespan -> init_db -> create_all) so the
    suite runs against a real schema on a fresh runner instead of relying on a
    pre-seeded local DB file. The engine is disposed afterwards so each test's
    event loop gets its own pooled connections.
    """
    asyncio.run(init_db())
    asyncio.run(engine.dispose())


@pytest.fixture(autouse=True)
def clear_rate_limiter():
    # Clear in-memory rate limiter before each test to avoid cross-test contamination
    try:
        from app.core.rate_limiter import get_rate_limiter
        rl = get_rate_limiter()
        rl._in_memory_fallback.clear()
    except:
        pass
    yield
    try:
        from app.core.rate_limiter import get_rate_limiter
        rl = get_rate_limiter()
        rl._in_memory_fallback.clear()
    except:
        pass
