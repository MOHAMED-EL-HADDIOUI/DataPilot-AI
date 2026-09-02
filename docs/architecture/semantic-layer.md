# Semantic Layer

- `MetricDefinition {name, expression, description}` + `MetricVersion {version, change_reason}` `app/models/entities.py:430`
- `Memory {type, key, value, embedding_vector VectorCompat}` `app/services/memory.py:1` pgvector `cosine_distance` + HNSW
- API `POST /api/metrics` creates v1, `PATCH /api/metrics/{id}` creates v+1
- UI `/metrics` create + version history
