# Demo Story — The 60-Second Loop

1. Revenue drops → Alert `Revenue Drop >10%` fires (deterministic %)
2. DataPilot investigates → Europe -6.2%, Product X -4.8% (evidence)
3. Graph explains finding → Evidence: Q-392, Dataset orders, Rows 284k, Period June→July
4. AI generates recommendation → Investigate Product X availability
5. Manager assigns action → `@Sarah` comment
6. Goal monitors outcome → Europe Revenue Goal +20% (AT RISK)
7. DataPilot reports outcome → +7.3% after 30 days → SUCCESS

This is the primary portfolio narrative — see `/investigations/{id}` and `#demo` 24s tour.

Every step of the loop is backed by verified evidence: the alert engine runs as a Celery task every 5 minutes (live-verified in Docker after the per-task asyncpg engine fix), the investigation evidence graph and trust score are E2E-tested (`tests/e2e/alerts.spec.ts`, `tests/e2e/investigations.spec.ts` — 26/26 suite passing), and the SQL behind every number passed the SQLGlot security gate before execution.
