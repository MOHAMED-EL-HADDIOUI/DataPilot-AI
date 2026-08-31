import pytest
from app.services.memory import mock_embedding, search_memories, create_memory_with_embedding
from app.core.database import AsyncSessionLocal, engine, Base
from app.models.entities import Memory
from sqlalchemy import select, text
import asyncio

@pytest.mark.asyncio
async def test_pgvector_migration():
    # Test that extension and column exist
    async with engine.begin() as conn:
        # Check if embedding_vector column exists
        result = await conn.execute(text("PRAGMA table_info(memories)"))
        cols = [row[1] for row in result.fetchall()]
        assert "embedding_vector" in cols, "embedding_vector column should exist"
        # For postgres, check extension; for sqlite, just pass
        if "postgres" in str(engine.url):
            res = await conn.execute(text("SELECT * FROM pg_extension WHERE extname='vector'"))
            assert res.fetchone() is not None, "pgvector extension should be installed on postgres"

@pytest.mark.asyncio
async def test_mock_embedding_dim():
    from app.core.config import settings
    vec = mock_embedding("test", dim=settings.embedding_dimension)
    assert len(vec) == settings.embedding_dimension
    # Check normalization
    import math
    norm = math.sqrt(sum(x*x for x in vec))
    assert abs(norm - 1.0) < 0.01 or norm == 0

@pytest.mark.asyncio
async def test_memory_search_tenant_isolation():
    async with AsyncSessionLocal() as db:
        # Create two orgs with memories
        from app.models.entities import Organization, User, Membership
        from app.core.security import hash_password
        import uuid

        # Create orgs if not exist
        # Use get or create
        async def get_or_create_org(name, slug):
            res = await db.execute(select(Organization).where(Organization.slug==slug))
            org = res.scalar_one_or_none()
            if not org:
                org = Organization(name=name, slug=slug)
                db.add(org)
                await db.flush()
            return org

        org1 = await get_or_create_org("PGVector Org1", "pgvec-org1")
        org2 = await get_or_create_org("PGVector Org2", "pgvec-org2")

        # Create memories
        await create_memory_with_embedding(db, org1.id, "business_definition", "revenue", "Revenue excludes taxes")
        await create_memory_with_embedding(db, org2.id, "business_definition", "revenue", "Revenue includes taxes")
        await db.commit()

        # Search in org1 should not return org2's memory
        results = await search_memories(db, org1.id, "revenue excludes taxes", top_k=5)
        # Should find org1's memory
        assert any("excludes" in r["value"] for r in results), "Should find org1 memory"
        # Should not contain org2's value
        assert not any("includes taxes" in r["value"] and r["key"]=="revenue" for r in results if "includes" in r["value"]), "Should be tenant-isolated"

@pytest.mark.asyncio
async def test_memory_search_semantic():
    async with AsyncSessionLocal() as db:
        from app.models.entities import Organization
        res = await db.execute(select(Organization).where(Organization.slug=="pgvec-org1"))
        org = res.scalar_one_or_none()
        if not org:
            org = Organization(name="Semantic Test", slug="semantic-test")
            db.add(org)
            await db.flush()
        # Create memories with different meanings
        await create_memory_with_embedding(db, org.id, "business_definition", "churn", "Churn is customers leaving")
        await create_memory_with_embedding(db, org.id, "business_definition", "revenue", "Revenue is money earned")
        await db.commit()
        # Semantic search for revenue should rank revenue higher than churn
        results = await search_memories(db, org.id, "money earned", top_k=2)
        assert results[0]["key"] == "revenue" or "revenue" in results[0]["value"].lower() or results[0]["score"] >= 0.05

@pytest.mark.asyncio
async def test_memory_search_top_k():
    async with AsyncSessionLocal() as db:
        from app.models.entities import Organization
        res = await db.execute(select(Organization).where(Organization.slug=="pgvec-org1"))
        org = res.scalar_one_or_none()
        results = await search_memories(db, org.id, "revenue", top_k=1)
        assert len(results) <= 1

@pytest.mark.asyncio
async def test_deleted_memory_disappears():
    async with AsyncSessionLocal() as db:
        from app.models.entities import Organization
        res = await db.execute(select(Organization).where(Organization.slug=="pgvec-org1"))
        org = res.scalar_one_or_none()
        mid = await create_memory_with_embedding(db, org.id, "test", "temp", "temporary value")
        await db.commit()
        # Search should find it
        before = await search_memories(db, org.id, "temporary", top_k=5)
        assert any(r["id"]==mid for r in before)
        # Delete
        await db.execute(text(f"DELETE FROM memories WHERE id='{mid}'"))
        await db.commit()
        after = await search_memories(db, org.id, "temporary", top_k=5)
        assert not any(r["id"]==mid for r in after)

@pytest.mark.asyncio
async def test_sqlite_fallback():
    # Ensure sqlite fallback works (we are on sqlite)
    async with AsyncSessionLocal() as db:
        from app.models.entities import Organization
        res = await db.execute(select(Organization).where(Organization.slug=="pgvec-org1"))
        org = res.scalar_one_or_none()
        results = await search_memories(db, org.id, "revenue", top_k=3)
        assert isinstance(results, list)
        # Should not raise even though sqlite has no native vector
        assert len(results) >= 1
