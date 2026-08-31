# SQL Security — DataPilot AI

Pipeline:

```
LLM SQL
 ↓ SQLGlot parse (Postgres dialect)
 ↓ forbidden keywords: INSERT/UPDATE/DELETE/DROP/ALTER/TRUNCATE/CREATE/COPY/GRANT/REVOKE...
 ↓ pg_catalog block, forbidden funcs: pg_read_file, pg_ls_dir, pg_sleep, lo_import...
 ↓ only SELECT / UNION allowed
 ↓ table allowlist (single dataset table)
 ↓ column auth (optional)
 ↓ JOIN ≤5
 ↓ LIMIT enforcement (default 1000, max 10000)
 ↓ sanitized SQL → read-only transaction + statement_timeout 30s
 ↓ execution (sync engine, timeout 30s for SQLite)
```

## Implementation

`app/services/sql_security.py`:

- `validate_sql(sql, allowed_tables, allowed_columns=None) -> (ok, err, sanitized)`
- `sanitize_table_name(name) -> safe_name`

Never rely on prompt instructions alone.

## Tests

`tests/unit/test_sql_security.py` (12 tests) and `tests/security/test_security.py` (SQL injection parametrized).

## Viewer Restriction

`POST /api/query` checks `membership.role != "viewer"` → 403.

## Evidence

Every chat response returns `evidence: {dataset, table, rows_analyzed, duration_ms, sql}` and SQL block in UI with “Read-only • Validated”.
