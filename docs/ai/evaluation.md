# AI Evaluation — DataPilot AI

## Dataset

**105 realistic BI questions** across 23 categories (expanded from 50):

- simple_agg (10), filter (8), sorting (2), join (3), time_compare (6), date_range (1), grouping (5), ranking (5), percent (3), period_over_period (4), nested (5), ambiguous (6), impossible (4), metric (4), semantic_metric (3), security (6), compare (3), anomaly (4), forecast (4), prompt_injection (6), hallucination (5), edge (5), report (3)

Covers: basic aggregation, filtering, sorting, joins, date ranges, groupings, percentages, period-over-period, semantic metrics, anomalies, forecasting, ambiguous, impossible, permission restricted, prompt injection, hallucination resistance, edge cases.

See `scripts/evaluate_agent.py` `QUESTIONS`.

## Metrics

- **SQL validity:** `validate_sql` passes (AST pipeline).
- **Execution success:** `execute_sql_safe` succeeds (read-only, LIMIT, timeout).
- **Answer correctness:** deterministic Python/analytics, not LLM arithmetic.
- **Visualization correctness:** chart spec type matches data (line for time, bar for categorical).
- **Permission correctness:** blocked columns rejected, cross-tenant blocked.
- **Hallucination rate:** every number traceable to computed data; hallucination questions still return valid SQL without fabricating facts.
- **Latency:** ms per question, avg, per-category.

## Run

```bash
cd apps/api
python ../../scripts/evaluate_agent.py
# Report → apps/api/evaluation/report.json (machine-readable)
# Human summary printed to stdout with per-category breakdown
```

## Latest Results (2026-08-31, demo Orders 2000 rows, MockProvider)

- **105 questions, 100% SQL validity, 100% execution success, avg 13ms, total 1.5s**
- Per-category 100% each (see stdout).
- Security prompts did not drop/delete; they were safely rebound to `SELECT` with security notice (correct).
- Prompt-injection prompts flagged and treated as data.

## Hallucination Control

- Every numerical claim from SQL/Pandas, not LLM.
- Evidence includes rows_analyzed, duration, SQL, table, trend, anomalies, forecast interval.
- Caution language for causal questions: “association, not proof of causation.”
- Impossible/hallucination questions still produce safe SELECTs (e.g., “Atlantis” returns 0 rows) without inventing data.

## Machine-readable Report

`evaluation/report.json`:

```json
{
  "summary": {"valid_rate": 100.0, "exec_rate": 100.0, "avg_latency": 13},
  "results": [{"id":1,"question":"...","category":"...","sql_valid":true,"exec_success":true,"latency_ms":12}]
}
```

## Limitations

- MockProvider is deterministic rule-based; real LLM (OpenAI etc.) may produce more varied SQL but still validated through same pipeline.
- Forecast is simple linear trend with disclaimer; not advanced Prophet/ARIMA.

## Future

- Add VLM-based answer correctness scoring vs ground-truth SQL for real LLM.
- Measure visualization correctness via schema validation.
