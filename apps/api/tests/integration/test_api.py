import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import Base, engine, AsyncSessionLocal
import asyncio

@pytest.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # no drop for persistence

@pytest.mark.asyncio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/")
        assert r.status_code == 200

@pytest.mark.asyncio
async def test_register_login():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post("/api/auth/register", json={"email":"testint@example.com","password":"testpass123","full_name":"Test"})
        assert r.status_code in (200,400)  # 400 if already exists
        if r.status_code==200:
            tok = r.json()["access_token"]
            assert tok
            me = await ac.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"})
            assert me.status_code==200
            assert me.json()["email"]=="testint@example.com"

@pytest.mark.asyncio
async def test_dataset_upload():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        reg = await ac.post("/api/auth/register", json={"email":"uploader@example.com","password":"testpass123","full_name":"Uploader"})
        if reg.status_code!=200:
            # login
            reg = await ac.post("/api/auth/login", json={"email":"uploader@example.com","password":"testpass123"})
        tok = reg.json()["access_token"]
        me = await ac.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"})
        org = me.json()["organizations"][0]["id"]
        csv_content = b"a,b\n1,2\n3,4\n"
        files = {"file": ("test.csv", csv_content, "text/csv")}
        data = {"organization_id": org, "name": "test-ds"}
        r = await ac.post("/api/datasets/upload", headers={"Authorization": f"Bearer {tok}"}, files=files, data=data)
        assert r.status_code==200
        assert r.json()["profile"]["row_count"]==2
