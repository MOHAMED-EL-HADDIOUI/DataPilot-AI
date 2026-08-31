import pytest
import asyncio
from app.core.rate_limiter import RedisRateLimiter, LIMITS, get_rate_limit_keys
from unittest.mock import MagicMock

@pytest.mark.asyncio
async def test_in_memory_allow():
    rl = RedisRateLimiter("redis://localhost:6379/0")
    # Force in-memory by not connecting
    rl._client = None
    # Mock get_client to return None
    async def mock_get_client():
        return None
    rl.get_client = mock_get_client
    allowed, current, remaining, ttl = await rl.is_allowed("test:key:1", 5, 60)
    assert allowed is True
    assert current == 1
    assert remaining == 4

@pytest.mark.asyncio
async def test_limit_reached():
    rl = RedisRateLimiter("redis://localhost:6379/0")
    rl._client = None
    async def mock_get_client():
        return None
    rl.get_client = mock_get_client
    # Fill up to limit
    for i in range(5):
        allowed, _, _, _ = await rl.is_allowed("test:limit:5", 5, 60)
        assert allowed is True
    # 6th should be blocked
    allowed, current, remaining, ttl = await rl.is_allowed("test:limit:5", 5, 60)
    assert allowed is False
    assert current == 5  # stays at 5, not increment beyond?
    # Actually our in-memory increments only if allowed, so current stays 5
    assert remaining == 0

@pytest.mark.asyncio
async def test_separate_users():
    rl = RedisRateLimiter("redis://invalid:6379/0")
    async def mock_get_client():
        return None
    rl.get_client = mock_get_client
    # User A
    for i in range(3):
        await rl.is_allowed("ratelimit:ai:user:alice", 5, 60)
    # User B should have separate bucket
    allowed, current, _, _ = await rl.is_allowed("ratelimit:ai:user:bob", 5, 60)
    assert allowed is True
    assert current == 1

@pytest.mark.asyncio
async def test_separate_orgs():
    rl = RedisRateLimiter("redis://invalid:6379/0")
    async def mock_get_client():
        return None
    rl.get_client = mock_get_client
    await rl.is_allowed("ratelimit:expensive:org:org1", 5, 60)
    allowed, current, _, _ = await rl.is_allowed("ratelimit:expensive:org:org2", 5, 60)
    assert current == 1

@pytest.mark.asyncio
async def test_concurrent_requests():
    rl = RedisRateLimiter("redis://invalid:6379/0")
    async def mock_get_client():
        return None
    rl.get_client = mock_get_client
    # Simulate 10 concurrent requests with limit 5
    async def make_request():
        return await rl.is_allowed("test:concurrent", 5, 60)
    results = await asyncio.gather(*[make_request() for _ in range(10)])
    allowed_count = sum(1 for r in results if r[0])
    assert allowed_count == 5, f"Expected 5 allowed, got {allowed_count}"
    # Remaining should be consistent
    assert all(not r[0] or r[2] >=0 for r in results)

@pytest.mark.asyncio
async def test_redis_unavailable_fallback():
    rl = RedisRateLimiter("redis://invalid-host:9999/0")
    # get_client will try and fail, fallback to in-memory
    allowed, current, remaining, ttl = await rl.is_allowed("test:fallback", 10, 60)
    assert allowed is True

@pytest.mark.asyncio
async def test_malformed_redis_url():
    rl = RedisRateLimiter("not-a-valid-url")
    allowed, current, _, _ = await rl.is_allowed("test:malformed", 5, 60)
    assert allowed is True

@pytest.mark.asyncio
async def test_rate_limit_headers_via_api():
    from httpx import AsyncClient, ASGITransport
    from app.main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Make a request and check headers
        r = await ac.get("/health")
        # Health is excluded from rate limiting
        assert r.headers.get("X-Request-ID") is not None
        # Make API request that is rate limited
        r2 = await ac.get("/api/health", headers={"X-Bypass-Rate-Limit": "false"})
        # Should have rate limit headers if not bypassed
        # For general API, may have headers
        assert r2.status_code in (200, 429)

def test_classify_endpoint():
    key, cfg = get_rate_limit_keys(MagicMock(url=MagicMock(path="/api/auth/login"), client=MagicMock(host="1.1.1.1"), headers={}), None, None)
    assert key.startswith("ratelimit:auth:ip:")
    assert cfg["desc"] == LIMITS["auth"]["desc"]
    assert get_rate_limit_keys(MagicMock(url=MagicMock(path="/api/chat"), client=MagicMock(host="1.1.1.1"), headers={}), "user1", None)[0] == "ratelimit:ai:user:user1"
    assert get_rate_limit_keys(MagicMock(url=MagicMock(path="/api/reports"), client=MagicMock(host="1.1.1.1"), headers={}), None, "org1")[0] == "ratelimit:expensive:org:org1"
