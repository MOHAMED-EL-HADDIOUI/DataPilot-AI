# Enterprise Security

- Audit center `app/routers/extras.py:125` `GET /api/audit-logs` owner/admin, filters user/org/event/resource/date
- API keys `app/models/entities.py:268` hashed, `POST /api/share-links` opaque `secrets.token_urlsafe(32)` `visibility` `expires_at` `is_revoked` `app/routers/extras.py:200`
- Scopes `dataset.read/write`, `query.execute`, `ai.use` — role hierarchy baseline
- Tenant isolation: every model/query filters `organization_id`; repo-wide audit this pass found 4 gaps, all fixed with regression tests (`tests/integration/test_tenant_isolation_gaps.py`, 4/4)
- CORS environment-aware (`app/main.py`): production never `*`, explicit origins, invalid/missing prod config fails safely; dev allows localhost — 8 tests (`tests/unit/test_cors.py`)
- CI/CD: all third-party GitHub Actions pinned to full 40-char commit SHAs (`ci.yml`, `deploy.yml`); Semgrep `--error` hard gate — 0 findings (1681 rules, 151 files)
- SQL injection: dynamic SQL eliminated — values as bound parameters, identifiers via strict allowlist, `text()` replaced with SQLAlchemy `select()/insert()/update()` where practical
- Terraform: RDS CloudWatch log exports + KMS key with rotation, 30-day backups, storage encryption, deletion protection, SG restricted to app SG (`infrastructure/terraform/main.tf` — `fmt` + `validate` PASS)
- Docker: 6 services all healthy via per-service compose healthchecks (worker `celery inspect ping`, beat PID-1 check); no secrets in images or logs

**Readiness:** Enterprise-demo ready / Portfolio ready / Conditionally production ready — full evidence in `docs/FINAL_VERIFICATION_2_0.md`
