"""Regression tests for cross-tenant authorization gaps found and fixed during
the enterprise hardening pass (see docs/FINAL_VERIFICATION_2_0.md).

Covered gaps:
1. POST /api/dashboards/{id}/widgets — membership must be checked against the
   dashboard's organization, not a client-supplied payload value.
2. POST /api/reports — a foreign-org dataset_id must not leak that dataset's
   data into the generated report.
3. POST /api/brief/generate — a foreign-org dataset_id must not pull another
   organization's data into the brief.
4. POST /api/investigations — a foreign-org dataset_id must not leak another
   organization's dataset content into investigation steps.
"""
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import engine, Base


@pytest.fixture(autouse=True)
async def setup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


async def _bootstrap(ac: AsyncClient):
    """Create two orgs (Alice/Org T1, Bob/Org T2) and one dataset in Org T1."""

    async def get_token(email, pwd, name, org_name):
        r = await ac.post("/api/auth/register", json={"email": email, "password": pwd, "full_name": name, "organization_name": org_name})
        if r.status_code == 200:
            return r.json()["access_token"]
        r2 = await ac.post("/api/auth/login", json={"email": email, "password": pwd})
        return r2.json()["access_token"]

    tok1 = await get_token("t1alice@isogap.com", "pass12345", "Alice T1", "IsoGapOrg1")
    tok2 = await get_token("t2bob@isogap.com", "pass12345", "Bob T2", "IsoGapOrg2")
    me1 = await ac.get("/api/auth/me", headers={"Authorization": f"Bearer {tok1}"})
    me2 = await ac.get("/api/auth/me", headers={"Authorization": f"Bearer {tok2}"})
    org1 = me1.json()["organizations"][0]["id"]
    org2 = me2.json()["organizations"][0]["id"]
    csv = b"region,amount\nnorth,100\nsouth,50\n"
    files = {"file": ("isogap.csv", csv, "text/csv")}
    up = await ac.post(
        "/api/datasets/upload",
        headers={"Authorization": f"Bearer {tok1}"},
        files=files,
        data={"organization_id": org1},
    )
    assert up.status_code == 200
    return tok1, tok2, org1, org2, up.json()["id"]


@pytest.mark.asyncio
async def test_add_widget_checks_dashboard_org_not_payload():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        tok1, tok2, org1, org2, ds_id = await _bootstrap(ac)
        # Alice creates a dashboard in Org1
        d = await ac.post(
            "/api/dashboards",
            headers={"Authorization": f"Bearer {tok1}"},
            json={"organization_id": org1, "name": "IsoGap Dashboard"},
        )
        assert d.status_code == 200
        dash_id = d.json()["id"]
        # Bob (Org2, analyst of his own org only) tries to add a widget to
        # Alice's dashboard while claiming membership of org1 via payload.
        w = await ac.post(
            f"/api/dashboards/{dash_id}/widgets",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"organization_id": org1, "type": "chart", "title": "Injected"},
        )
        assert w.status_code == 403, "add_widget must check the dashboard's org, not the payload"


@pytest.mark.asyncio
async def test_create_report_foreign_dataset_not_leaked():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        tok1, tok2, org1, org2, ds_id = await _bootstrap(ac)
        # Bob creates a report in his own org referencing Alice's dataset id
        r = await ac.post(
            "/api/reports",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"organization_id": org2, "dataset_id": ds_id, "title": "Bob Report"},
        )
        assert r.status_code == 200
        body = r.text
        assert "isogap.csv" not in body, "foreign-org dataset metadata must not leak into report"
        # The report must not include the foreign dataset's overview section
        sections = r.json().get("content", {}).get("sections", [])
        assert not any(s.get("type") == "kpi" for s in sections), "foreign dataset rows/quality must not appear"


@pytest.mark.asyncio
async def test_generate_brief_foreign_dataset_not_leaked():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        tok1, tok2, org1, org2, ds_id = await _bootstrap(ac)
        r = await ac.post(
            "/api/brief/generate",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"organization_id": org2, "dataset_id": ds_id},
        )
        assert r.status_code == 200
        body = r.text
        assert "isogap.csv" not in body, "foreign-org dataset name must not leak into brief"
        assert "north" not in body and "south" not in body, "foreign-org dataset values must not leak into brief"


@pytest.mark.asyncio
async def test_create_investigation_foreign_dataset_not_leaked():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        tok1, tok2, org1, org2, ds_id = await _bootstrap(ac)
        r = await ac.post(
            "/api/investigations",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"organization_id": org2, "dataset_id": ds_id, "question": "Why did revenue drop?"},
        )
        assert r.status_code == 200
        body = r.text
        assert "isogap.csv" not in body, "foreign-org dataset name must not leak into investigation"
        # Investigation must not execute SQL against the foreign dataset's table
        assert "isogap" not in body.replace("isogap.csv", "")
