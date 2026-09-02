from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.core.database import init_db, get_db
from app.core.deps import get_current_user
from app.models.entities import User, Organization, Membership
from app.routers import auth as auth_router
from app.routers import datasets as datasets_router
from app.routers import chat as chat_router
from app.routers import extras as extras_router
from app.routers import alerts as alerts_router
from app.routers import analyses as analyses_router
from app.routers import insights as insights_router
from app.routers import brief as brief_router
from app.routers import collab as collab_router
from app.routers import quality as quality_router
from app.routers import scenarios as scenarios_router
from app.routers import lineage as lineage_router
from app.routers import usage as usage_router
from app.routers import copilot as copilot_router
from app.routers import investigations as investigations_router

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)

def validate_production_config():
    if settings.environment == "production":
        errors = []
        # Require secure secrets
        if "change-me" in settings.secret_key or len(settings.secret_key) < 32:
            errors.append("SECRET_KEY must be changed from default in production")
        if "change-me" in settings.jwt_secret or len(settings.jwt_secret) < 32:
            errors.append("JWT_SECRET must be changed from default in production")
        # Require PostgreSQL
        if "sqlite" in settings.database_url:
            errors.append("DATABASE_URL must be PostgreSQL in production (not SQLite)")
        # Require Redis
        if not settings.redis_url or "localhost" in settings.redis_url:
            logger.warning("REDIS_URL is localhost in production - ensure it points to managed Redis")
        # Disable demo if not explicitly allowed?
        # Validate required env
        if not settings.cors_origins or settings.cors_origins == "*":
            logger.warning("CORS_ORIGINS should be explicitly set in production")
        if errors:
            raise RuntimeError("Production config validation failed: " + "; ".join(errors))
        logger.info("Production config validated")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Validate production config before anything
    validate_production_config()
    await init_db()
    # Check Redis connectivity in production
    if settings.environment == "production" or settings.redis_required:
        try:
            from app.core.rate_limiter import get_rate_limiter
            rl = get_rate_limiter()
            client = await rl.get_client()
            if client is None and settings.redis_required:
                raise RuntimeError("Redis required but unavailable in production")
        except Exception as e:
            logger.error(f"Redis check failed: {e}")
            if settings.redis_required:
                raise
            else:
                logger.warning("Proceeding with in-memory fallback for rate limiting")
    # seed demo data if enabled
    if settings.enable_demo_mode:
        try:
            from app.seed import seed_demo
            from app.core.database import AsyncSessionLocal
            async with AsyncSessionLocal() as db:
                await seed_demo(db)
        except Exception as e:
            logger.warning(f"Demo seed failed: {e}")
    yield

app = FastAPI(title="DataPilot AI API", version="1.0.0", description="Secure AI Business Intelligence Agent", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip() if o.strip() != "*"]
# Production: never allow wildcard, require explicit origins
if settings.environment == "production":
    if not origins:
        raise RuntimeError("CORS_ORIGINS must be explicitly configured in production (no wildcard)")
    cors_origins = origins
    allow_creds = True
else:
    # Development: default to localhost:3000 if not configured, never wildcard
    cors_origins = origins if origins else ["http://localhost:3000"]
    allow_creds = True
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=allow_creds,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Fix auth/me endpoint with proper dependency
from fastapi import Security
from fastapi.security import HTTPBearer
security = HTTPBearer(auto_error=False)
from app.core.security import decode_token

@app.get("/api/auth/me")
async def get_me(credentials: HTTPAuthorizationCredentials = Depends(security), db: AsyncSession = Depends(get_db)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    user_id = payload.get("sub")
    res = await db.execute(select(User).where(User.id==user_id))
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # get orgs
    mems = await db.execute(select(Membership).where(Membership.user_id==user.id))
    memberships = mems.scalars().all()
    orgs = []
    for mm in memberships:
        org = (await db.execute(select(Organization).where(Organization.id==mm.organization_id))).scalar_one_or_none()
        if org:
            orgs.append({"id": org.id, "name": org.name, "slug": org.slug, "role": mm.role})
    return {"id": user.id, "email": user.email, "full_name": user.full_name, "organizations": orgs}

app.include_router(auth_router.router)
app.include_router(datasets_router.router)
app.include_router(chat_router.router)
app.include_router(extras_router.router)
app.include_router(alerts_router.router)
app.include_router(analyses_router.router)
app.include_router(insights_router.router)
app.include_router(brief_router.router)
app.include_router(collab_router.router)
app.include_router(quality_router.router)
app.include_router(scenarios_router.router)
app.include_router(lineage_router.router)
app.include_router(usage_router.router)
app.include_router(copilot_router.router)
app.include_router(investigations_router.router)

@app.get("/")
async def root():
    return {"service": "DataPilot AI API", "version": "1.0.0", "status": "running"}

@app.get("/health")
async def health():
    return {"status":"ok"}

@app.get("/liveness")
async def liveness():
    return {"status":"ok", "check":"liveness"}

@app.get("/readiness")
async def readiness():
    # Check critical dependencies without exposing secrets
    checks = {}
    # DB
    try:
        from app.core.database import engine
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as e:
        checks["database"] = f"error: {type(e).__name__}"
    # Redis
    try:
        from app.core.rate_limiter import get_rate_limiter
        rl = get_rate_limiter()
        client = await rl.get_client()
        if client:
            await client.ping()
            checks["redis"] = "ok"
        else:
            checks["redis"] = "fallback (in-memory)" if settings.environment != "production" else "unavailable"
    except Exception as e:
        checks["redis"] = f"error: {type(e).__name__}"
    # Overall
    db_ok = checks.get("database") == "ok"
    redis_ok = checks.get("redis") in ("ok", "fallback (in-memory)")
    status = "ok" if db_ok else "degraded"
    code = 200 if db_ok else 503
    from fastapi.responses import JSONResponse
    return JSONResponse(content={"status": status, "checks": checks}, status_code=code)

# Rate limiting + Security headers + observability (Redis-backed, layered, atomic)
from app.core.rate_limiter import get_rate_limiter, classify_endpoint, get_rate_limit_keys
from app.core.security import decode_token as _decode_token_for_rate_limit

@app.middleware("http")
async def security_and_observability(request, call_next):
    import uuid, time
    request_id = str(uuid.uuid4())[:8]
    start = time.time()
    # Extract user/org for layered rate limiting (best-effort, no DB hit)
    user_id = None
    org_id = None
    try:
        auth = request.headers.get("authorization") or request.headers.get("Authorization")
        if auth and auth.lower().startswith("bearer "):
            tok = auth.split(" ",1)[1].strip()
            payload = _decode_token_for_rate_limit(tok)
            if payload:
                user_id = payload.get("sub")
                # Org not in token; will be IP fallback for now, but chat payload has org_id
    except:
        pass

    # Rate limiting (skip health/liveness/readiness)
    if request.url.path not in ("/health", "/", "/api/health", "/liveness", "/readiness"):
        # Check if we should enforce Redis in production
        limiter = get_rate_limiter()
        # Get layered key and limits
        try:
            # For AI endpoints, user_id may be None on first request before auth; fallback to IP
            key, cfg = get_rate_limit_keys(request, user_id, org_id)
            limit = cfg["limit"]
            window = cfg["window"]
            allowed, current, remaining, ttl = await limiter.is_allowed(key, limit, window)
            if not allowed:
                from fastapi.responses import JSONResponse
                headers = {
                    "X-Request-ID": request_id,
                    "Retry-After": str(ttl),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": str(remaining),
                    "X-RateLimit-Reset": str(ttl),
                }
                # Log rate limit event (observable)
                logger.warning(f"Rate limit exceeded key={key} limit={limit} window={window} current={current} rid={request_id}")
                return JSONResponse(status_code=429, content={"detail": f"Rate limit exceeded for {cfg['desc']}. Try again in {ttl}s."}, headers=headers)
            # Store for response headers later
            request.state.rate_limit_info = (limit, remaining, ttl)
        except Exception as e:
            logger.warning(f"Rate limiter error (fail open for dev): {e}")
            # Fail open in dev, fail closed if redis_required?
            if settings.environment == "production" and settings.redis_required:
                from fastapi.responses import JSONResponse
                return JSONResponse(status_code=503, content={"detail": "Rate limiter unavailable"}, headers={"X-Request-ID": request_id})

    response = await call_next(request)
    duration = int((time.time()-start)*1000)
    # Security headers
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time-ms"] = str(duration)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    # CSP: allow Swagger UI CDN on docs paths, keep strict elsewhere
    docs_paths = ("/docs", "/openapi.json", "/redoc", "/docs/oauth2-redirect")
    if any(request.url.path.startswith(p) for p in docs_paths):
        # Permissive for Swagger UI (cdn.jsdelivr.net + inline)
        csp = (
            "default-src 'self'; "
            "frame-ancestors 'none'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
            "style-src-elem 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
            "script-src-elem 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https://fastapi.tiangolo.com https://cdn.jsdelivr.net; "
            "font-src 'self' https://fonts.gstatic.com https://cdn.jsdelivr.net; "
            "connect-src 'self'"
        )
    else:
        csp = (
            "default-src 'self'; "
            "frame-ancestors 'none'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; "
            "img-src 'self' data:; "
            "connect-src 'self'"
        )
    response.headers["Content-Security-Policy"] = csp
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    # Rate limit headers if available
    if hasattr(request.state, "rate_limit_info"):
        limit, remaining, ttl = request.state.rate_limit_info
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(ttl)
    # Structured logging with correlation
    logger.info(f"{request.method} {request.url.path} {response.status_code} {duration}ms rid={request_id} ip={request.client.host if request.client else 'unknown'} user={user_id or '-'}")
    return response
