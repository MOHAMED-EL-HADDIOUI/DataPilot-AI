import pytest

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
