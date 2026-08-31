from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.models.entities import User, Organization, Membership
from app.schemas.common import RegisterRequest, LoginRequest, TokenResponse, UserOut
import re

router = APIRouter(prefix="/api/auth", tags=["auth"])

def slugify(name: str) -> str:
    s = re.sub(r'[^a-zA-Z0-9]+','-', name.lower()).strip('-')
    return s[:50] or "org"

@router.post("/register", response_model=TokenResponse)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email==payload.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(email=payload.email, hashed_password=hash_password(payload.password), full_name=payload.full_name, is_verified=True)
    db.add(user)
    await db.flush()
    org_name = payload.organization_name or f"{payload.full_name}'s Workspace"
    slug = slugify(org_name)
    # ensure unique slug
    base = slug
    i=1
    while True:
        check = await db.execute(select(Organization).where(Organization.slug==slug))
        if not check.scalar_one_or_none():
            break
        slug = f"{base}-{i}"
        i+=1
    org = Organization(name=org_name, slug=slug)
    db.add(org)
    await db.flush()
    membership = Membership(user_id=user.id, organization_id=org.id, role="owner")
    db.add(membership)
    await db.commit()
    access = create_access_token({"sub": user.id, "email": user.email})
    refresh = create_refresh_token({"sub": user.id})
    return TokenResponse(access_token=access, refresh_token=refresh)

@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(User).where(User.email==payload.email))
    user = res.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access = create_access_token({"sub": user.id, "email": user.email})
    refresh = create_refresh_token({"sub": user.id})
    return TokenResponse(access_token=access, refresh_token=refresh)

@router.post("/refresh", response_model=TokenResponse)
async def refresh(token: dict, db: AsyncSession = Depends(get_db)):
    refresh_token = token.get("refresh_token") if isinstance(token, dict) else None
    if not refresh_token:
        raise HTTPException(status_code=400, detail="Missing refresh_token")
    payload = decode_token(refresh_token)
    if not payload or payload.get("type")!="refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    user_id = payload.get("sub")
    res = await db.execute(select(User).where(User.id==user_id))
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    access = create_access_token({"sub": user.id, "email": user.email})
    new_refresh = create_refresh_token({"sub": user.id})
    return TokenResponse(access_token=access, refresh_token=new_refresh)

@router.get("/me", response_model=UserOut)
async def me(current_user: User = Depends(lambda: None)):
    # placeholder - actual deps injected in main
    pass
