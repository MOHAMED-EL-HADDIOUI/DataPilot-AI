# Threat Model — DataPilot AI

## Assets
- User credentials, JWTs, organizations, datasets (including PII), query logs, audit logs.

## Threats & Mitigations

| Threat | Mitigation |
|--------|------------|
| **SQL injection via LLM** | SQLGlot AST validation, forbidden ops list, table allowlist, LIMIT, read-only tx, viewer blocked from `/api/query` |
| **Prompt injection in dataset** | Flag suspicious phrases (“ignore previous instructions”), treat dataset content as data, strict tool schemas, system/developer instructions, output validation |
| **IDOR / tenant isolation bypass** | Every resource query filters `organization_id`; `Membership` check on every endpoint |
| **Privilege escalation** | `has_min_role` hierarchy viewer<analyst<admin<owner`; dataset delete requires owner/admin; audit logs admin-only |
| **Data exfiltration** | Column `is_blocked`/`is_masked`, PII detection, allowlist, rate limiting |
| **Malicious file upload** | `validate_upload`: size 50MB, extension allowlist, reject MZ executable, encoding/delimiter detection |
| **Brute force / abuse** | Rate limiting 100/60s per IP, bcrypt, JWT expiry (30m access, 7d refresh) |
| **SSRF** | No user-controlled SSRF surface (connectors use allowlisted configs, not raw URLs) |
| **Secrets exposure** | Never expose to frontend; env-based, `.env.example` without secrets, docs warn not to commit `.env` |
| **XSS / CSRF** | React escaping, security headers (CSP, X-Frame DENY, HSTS, nosniff), JWT in Authorization header (not cookie) |

## Trust Boundaries
- LLM output is **untrusted** → must pass security pipeline before execution.
- Dataset content is **untrusted data** → never treated as instruction.
- User input is **untrusted** → validated via Pydantic, Zod, Pydantic Settings.

## Audit & Observability
- `AuditLog` for dataset upload, etc.
- `QueryLog` for every SQL execution.
- Request ID + duration logging, security headers.
- Admin observability endpoint: datasets/queries counts.
