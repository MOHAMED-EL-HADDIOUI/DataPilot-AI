# AI Agent Architecture — DataPilot AI

## Principles
- LLM for orchestration, interpretation, explanation, planning — **not** arithmetic.
- Every numerical claim traceable to computed data (SQL result, Pandas).
- Structured outputs everywhere (`LLMProvider.structured_output`).
- Deterministic fallback (MockProvider) on provider failure.

## Provider Abstraction

```python
class LLMProvider(Protocol):
    async def generate(messages: list[dict], **kw) -> str: ...
    async def structured_output(messages, schema: dict, **kw) -> dict: ...
```

Implementations: `OpenAICompatibleProvider` (OpenAI/Mistral/DeepSeek/Ollama), `MockProvider` (rule-based).

Selection in `get_provider()` via env priority. `MockProvider` extracts table from system prompt (`Use table "xxx"`) and matches intents:

- `customer + most/top` → `GROUP BY customer_id ORDER BY SUM(amount) DESC`
- `product + decline/growth` → `GROUP BY product`
- `compare/between` → `GROUP BY region`
- `why/decline/drop` → monthly revenue
- `anomalous/unusual` → `ORDER BY amount DESC LIMIT 20` (SQLite-compatible)
- etc.

On any LLM exception, `_llm_generate_sql` falls back to Mock.

## Tools (12)

```
inspect_schema, search_data_catalog, search_business_definitions,
generate_sql, validate_sql, execute_sql,
run_python_analysis, calculate_metric, create_chart,
detect_anomalies, forecast_series, compare_segments,
save_insight, search_memory, save_memory, generate_report
```

Orchestrator dynamically chooses tools via LLM planning + heuristic fallback. Trace shown to user:

```
✓ Understanding question
✓ Checking business definitions
✓ Inspecting dataset
✓ Building query
✓ Validating query
✓ Running analysis
✓ Detecting key drivers
✓ Building visualization
✓ Preparing explanation
```

Hidden chain-of-thought never exposed.

## SQL Security Pipeline

`validate_sql` → `execute_sql_safe`:

```
LLM SQL
 ↓ SQLGlot parse
 ↓ forbidden keywords (INSERT/DROP/...)
 ↓ pg_catalog block, forbidden functions (pg_read_file...)
 ↓ only SELECT / UNION allowed
 ↓ table allowlist (dataset.table_name)
 ↓ LIMIT enforcement (default 1000, max 10000)
 ↓ JOIN count ≤5
 ↓ sanitized SQL → read-only transaction + statement_timeout 30s
```

## Memory

`Memory(type, key, value)` — business_definition, metric_definition, dataset_context, user_preference, etc. Retrieved before each analysis and injected into system prompt. Stored with pgvector placeholder.

## Evaluation

See `docs/ai/evaluation.md`. 50 questions, 12 categories, metrics: SQL validity, execution success, latency. `scripts/evaluate_agent.py` → `evaluation/report.json` (100% valid/exec on demo data).

## Future

- Semantic retrieval via true pgvector cosine search.
- Multi-step tool chaining (inspect → compare segments → forecast).
- Streaming responses (SSE) for long analyses.
