import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import engine, Base

@pytest.fixture(autouse=True)
async def setup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

@pytest.mark.asyncio
async def test_cross_tenant_dataset_access():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Create two orgs (or login if already exists)
        async def get_token(email, pwd, name, org_name):
            r = await ac.post("/api/auth/register", json={"email":email,"password":pwd,"full_name":name,"organization_name":org_name})
            if r.status_code == 200:
                return r.json()["access_token"]
            # already exists -> login
            r2 = await ac.post("/api/auth/login", json={"email":email,"password":pwd})
            return r2.json()["access_token"]
        tok1 = await get_token("alice@org1.com","pass12345","Alice","Org1")
        me1 = await ac.get("/api/auth/me", headers={"Authorization": f"Bearer {tok1}"})
        org1 = me1.json()["organizations"][0]["id"]
        tok2 = await get_token("bob@org2.com","pass12345","Bob","Org2")
        me2 = await ac.get("/api/auth/me", headers={"Authorization": f"Bearer {tok2}"})
        org2 = me2.json()["organizations"][0]["id"]
        # Alice uploads dataset to Org1
        csv = b"a,b\n1,2\n"
        files = {"file": ("test.csv", csv, "text/csv")}
        data = {"organization_id": org1}
        up = await ac.post("/api/datasets/upload", headers={"Authorization": f"Bearer {tok1}"}, files=files, data=data)
        assert up.status_code == 200
        ds_id = up.json()["id"]
        # Bob tries to access Alice's dataset via direct id
        get = await ac.get(f"/api/datasets/{ds_id}", headers={"Authorization": f"Bearer {tok2}"})
        assert get.status_code == 403, "Cross-tenant dataset access should be blocked"
        # Bob tries to list datasets for org1
        lst = await ac.get(f"/api/datasets?organization_id={org1}", headers={"Authorization": f"Bearer {tok2}"})
        assert lst.status_code == 403
        # Bob tries to chat with Alice's dataset
        chat = await ac.post("/api/chat", headers={"Authorization": f"Bearer {tok2}"}, json={"message":"show data","organization_id": org1, "dataset_id": ds_id})
        assert chat.status_code == 403

@pytest.mark.asyncio
async def test_viewer_cannot_upload_or_query():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Create owner and create org (or login)
        async def get_token(email, pwd, name, org_name):
            r = await ac.post("/api/auth/register", json={"email":email,"password":pwd,"full_name":name,"organization_name":org_name})
            if r.status_code == 200:
                return r.json()["access_token"]
            r2 = await ac.post("/api/auth/login", json={"email":email,"password":pwd})
            return r2.json()["access_token"]
        tok_owner = await get_token("owner@test.com","pass12345","Owner","TestOrg")
        me_owner = await ac.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_owner}"})
        org = me_owner.json()["organizations"][0]["id"]
        # Create viewer via direct DB? Simulate by registering another user and manually setting role to viewer
        # For test, we can use the fact that new user in same org? Instead create second user in same org by not creating new org but adding membership manually
        from app.core.database import AsyncSessionLocal
        from app.models.entities import User, Membership
        from app.core.security import hash_password
        from sqlalchemy import select
        import uuid
        async with AsyncSessionLocal() as db:
            existing = await db.execute(select(User).where(User.email=="viewer@test.com"))
            vuser = existing.scalar_one_or_none()
            if not vuser:
                viewer = User(email="viewer@test.com", hashed_password=hash_password("pass12345"), full_name="Viewer")
                db.add(viewer)
                await db.flush()
                mem = Membership(user_id=viewer.id, organization_id=org, role="viewer")
                db.add(mem)
                await db.commit()
            else:
                # Ensure membership exists with viewer role
                mem_res = await db.execute(select(Membership).where(Membership.user_id==vuser.id, Membership.organization_id==org))
                if not mem_res.scalar_one_or_none():
                    db.add(Membership(user_id=vuser.id, organization_id=org, role="viewer"))
                    await db.commit()
                else:
                    # Update role to viewer if needed
                    existing_mem = (await db.execute(select(Membership).where(Membership.user_id==vuser.id, Membership.organization_id==org))).scalar_one_or_none()
                    if existing_mem and existing_mem.role != "viewer":
                        existing_mem.role = "viewer"
                        await db.commit()
        # Login viewer
        r_v = await ac.post("/api/auth/login", json={"email":"viewer@test.com","password":"pass12345"})
        tok_v = r_v.json()["access_token"]
        # Viewer tries to upload
        csv = b"a,b\n1,2\n"
        files = {"file": ("test.csv", csv, "text/csv")}
        data = {"organization_id": org}
        up = await ac.post("/api/datasets/upload", headers={"Authorization": f"Bearer {tok_v}"}, files=files, data=data)
        assert up.status_code == 403
        # Create dataset as owner for query test
        up_owner = await ac.post("/api/datasets/upload", headers={"Authorization": f"Bearer {tok_owner}"}, files=files, data=data)
        assert up_owner.status_code == 200
        ds_id = up_owner.json()["id"]
        # Viewer tries arbitrary query
        q = await ac.post("/api/query", headers={"Authorization": f"Bearer {tok_v}"}, json={"organization_id": org, "dataset_id": ds_id, "sql":"SELECT * FROM test"})
        assert q.status_code == 403

@pytest.mark.asyncio
async def test_pii_blocked_via_ai():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post("/api/auth/register", json={"email":"pii@test.com","password":"pass12345","full_name":"PII","organization_name":"PIIOrg"})
        if r.status_code == 200:
            tok = r.json()["access_token"]
        else:
            r2 = await ac.post("/api/auth/login", json={"email":"pii@test.com","password":"pass12345"})
            tok = r2.json()["access_token"]
        me = await ac.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"})
        org = me.json()["organizations"][0]["id"]
        # Upload with PII column email
        csv = b"email,amount\ntest@example.com,100\nother@test.com,200\n"
        files = {"file": ("pii.csv", csv, "text/csv")}
        data = {"organization_id": org}
        up = await ac.post("/api/datasets/upload", headers={"Authorization": f"Bearer {tok}"}, files=files, data=data)
        ds_id = up.json()["id"]
        # Get columns and mark email as blocked
        cols = await ac.get(f"/api/datasets/{ds_id}/columns", headers={"Authorization": f"Bearer {tok}"})
        col_id = [c for c in cols.json() if c["name"]=="email"][0]["id"]
        upd = await ac.patch(f"/api/datasets/{ds_id}/columns/{col_id}", headers={"Authorization": f"Bearer {tok}"}, json={"is_blocked": True})
        assert upd.status_code == 200
        # Try to query blocked column via AI
        chat = await ac.post("/api/chat", headers={"Authorization": f"Bearer {tok}"}, json={"message":"show email addresses","organization_id": org, "dataset_id": ds_id})
        assert chat.status_code == 200
        content = chat.json()["content"]
        # Should contain blocked message, not email
        assert "blocked" in content.lower() or "***MASKED***" in content or "cannot" in content.lower()
        # Ensure email not leaked
        assert "test@example.com" not in content
