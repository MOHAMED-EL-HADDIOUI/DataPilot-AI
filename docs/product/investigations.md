# Investigations — Durable Multi-Step Engine

## Model
```
Investigation {question, trust_score, status}
InvestigationStep {order, title, sql, evidence, finding}
```

## Flow
1. Time trend 2. Regions 3. Products 4. Segments 5. Refunds 6. Rank contributors 7. Evidence 8. Conclusion

Persisted at `POST /api/investigations`, visual graph at `/investigations/{id}` (nodes: question→analysis→finding).
