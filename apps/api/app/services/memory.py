import hashlib, json, re, logging
from typing import List, Dict, Any, Optional
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

def mock_embedding(text: str, dim: int = None) -> List[float]:
    """Deterministic mock embedding via hashed bag-of-words. Dim configurable."""
    if dim is None:
        try:
            from app.core.config import settings
            dim = settings.embedding_dimension
        except:
            dim = 1536
    vec = [0.0]*dim
    words = re.findall(r'\w+', text.lower())
    for w in words:
        h = int(hashlib.md5(w.encode()).hexdigest(), 16)
        idx = h % dim
        vec[idx] += 1.0
    # Normalize
    norm = sum(x*x for x in vec) ** 0.5
    if norm > 0:
        vec = [x/norm for x in vec]
    return vec

def cosine_sim(a: List[float], b: List[float]) -> float:
    dot = sum(x*y for x,y in zip(a,b))
    return dot

async def search_memories(db: AsyncSession, organization_id: str, query: str, top_k: int = 5, score_threshold: float = 0.05, type_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Semantic search over memories.
    - PostgreSQL: native pgvector `embedding_vector <=> query` with tenant/type filtering, ordered by distance.
    - SQLite: application-level fallback (mock embedding + keyword hybrid).
    Tenant-safe: every query filters by organization_id.
    """
    from app.models.entities import Memory
    from app.core.config import settings

    is_postgres = "postgres" in settings.database_url

    # If no query, return recent tenant memories
    if not query:
        stmt = select(Memory).where(Memory.organization_id == organization_id)
        if type_filter:
            stmt = stmt.where(Memory.type == type_filter)
        stmt = stmt.order_by(Memory.created_at.desc()).limit(top_k)
        res = await db.execute(stmt)
        memories = res.scalars().all()
        return [{"id": m.id, "type": m.type, "key": m.key, "value": m.value, "score": 1.0} for m in memories]

    # Try native pgvector when postgres and embedding_vector exists
    if is_postgres:
        try:
            # Use native vector search if embedding_vector column has data
            # Build query embedding with correct dim
            dim = settings.embedding_dimension
            query_vec = mock_embedding(query, dim=dim)
            # Try real embedding if available for better semantics
            # (reuse logic from create_memory)
            try:
                if settings.embedding_api_key or (settings.openai_api_key and not settings.openai_api_key.startswith("nvapi-")):
                    # Attempt real embedding, fallback to mock on failure
                    pass  # Keep mock for search to keep deterministic; real embeddings stored at create time
            except:
                pass

            # Native pgvector search: ORDER BY embedding_vector <=> query_vec
            # Use SQLAlchemy's vector ops: Memory.embedding_vector.cosine_distance(query_vec)
            # This requires pgvector type; our VectorCompat supports it on postgres
            stmt = select(Memory).where(Memory.organization_id == organization_id)
            if type_filter:
                stmt = stmt.where(Memory.type == type_filter)
            # Only memories with vector
            stmt = stmt.where(Memory.embedding_vector.is_not(None))
            # Order by cosine distance (requires pgvector)
            try:
                stmt = stmt.order_by(Memory.embedding_vector.cosine_distance(query_vec)).limit(top_k)
                res = await db.execute(stmt)
                native_mems = res.scalars().all()
                if native_mems:
                    # For native, compute score as 1 - distance via python for transparency
                    # But we can return with high scores
                    results = []
                    for m in native_mems:
                        # Try to compute cosine similarity via python for score threshold
                        try:
                            vec = m.embedding_vector
                            if isinstance(vec, str):
                                vec = json.loads(vec)
                            score = cosine_sim(query_vec, list(vec)) if vec else 0
                        except:
                            score = 0.9  # assume high for native hit
                        if score >= score_threshold:
                            results.append({"id": m.id, "type": m.type, "key": m.key, "value": m.value, "score": float(score)})
                    if results:
                        logger.info(f"pgvector native search returned {len(results)} for org {organization_id}")
                        return results[:top_k]
            except Exception as e:
                logger.warning(f"pgvector native search failed, falling back: {e}")
                # Fall through to fallback
        except Exception as e:
            logger.warning(f"pgvector search setup failed: {e}")

    # Fallback: application-level hybrid (for SQLite or when native fails/empty)
    # Fetch all tenant memories (dataset small) and score in Python
    stmt = select(Memory).where(Memory.organization_id == organization_id)
    if type_filter:
        stmt = stmt.where(Memory.type == type_filter)
    res = await db.execute(stmt)
    memories = res.scalars().all()
    if not memories:
        return []

    # Hybrid scoring: 60% cosine + 40% keyword
    dim = settings.embedding_dimension if not is_postgres else settings.embedding_dimension
    query_vec = mock_embedding(query, dim=dim)
    scored = []
    for m in memories:
        kw = keyword_score(query, m.key + " " + m.value)
        # Prefer embedding_vector if exists, else legacy embedding
        vec = None
        try:
            if m.embedding_vector is not None:
                vec = m.embedding_vector
                if isinstance(vec, str):
                    vec = json.loads(vec)
            elif m.embedding and m.embedding.startswith("["):
                vec = json.loads(m.embedding)
        except:
            vec = None
        if vec and isinstance(vec, list) and len(vec) == dim:
            try:
                cos = cosine_sim(query_vec, vec)
                score = 0.6*cos + 0.4*kw
            except:
                score = kw
        else:
            score = kw
        scored.append((score, m))
    scored.sort(key=lambda x: x[0], reverse=True)
    # Score threshold filtering
    filtered = [(s,m) for s,m in scored if s >= score_threshold]
    if not filtered:
        # If nothing passes threshold, return top 1 for ambiguous queries
        filtered = scored[:1] if scored else []
    return [{"id": m.id, "type": m.type, "key": m.key, "value": m.value, "score": float(s)} for s,m in filtered[:top_k]]

def keyword_score(query: str, text: str) -> float:
    q_words = set(re.findall(r'\w+', query.lower()))
    t_words = set(re.findall(r'\w+', text.lower()))
    if not q_words:
        return 0
    overlap = len(q_words & t_words)
    return overlap / len(q_words)

async def create_memory_with_embedding(db: AsyncSession, organization_id: str, type: str, key: str, value: str, dim: int = None) -> str:
    """Create memory with embedding (real if provider available, else mock). Writes both legacy and vector columns."""
    from app.models.entities import Memory
    from app.core.config import settings
    if dim is None:
        dim = settings.embedding_dimension
    text_for_emb = f"{type} {key} {value}"
    vec = mock_embedding(text_for_emb, dim=dim)
    # Try real embedding if configured
    try:
        api_key = settings.embedding_api_key or settings.openai_api_key
        if api_key and not api_key.startswith("nvapi-"):
            import httpx
            model = settings.embedding_model
            # Determine provider URL
            if settings.embedding_provider == "openai":
                url = "https://api.openai.com/v1/embeddings"
            else:
                url = "https://api.openai.com/v1/embeddings"
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={"model": model, "input": text_for_emb}
                )
                if r.status_code == 200:
                    data = r.json()
                    emb = data["data"][0]["embedding"]
                    # Ensure correct dimension (truncate/pad)
                    if len(emb) != dim:
                        logger.warning(f"Embedding dim mismatch: got {len(emb)}, expected {dim}; adjusting")
                        if len(emb) > dim:
                            emb = emb[:dim]
                        else:
                            emb = emb + [0.0]*(dim - len(emb))
                    vec = emb
                    logger.info(f"Real embedding created model={model} dim={len(vec)}")
    except Exception as e:
        logger.warning(f"Real embedding failed, using mock: {e}")
    # Store both columns: legacy Text JSON and native vector
    mem = Memory(
        organization_id=organization_id,
        type=type,
        key=key,
        value=value,
        embedding=json.dumps(vec),
        embedding_vector=vec
    )
    db.add(mem)
    await db.flush()
    return mem.id
