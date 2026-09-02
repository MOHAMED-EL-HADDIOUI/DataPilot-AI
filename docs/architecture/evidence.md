# Evidence Graph & Trust

- Every claim has `Evidence {dataset, table, rows, sql, calculation, source}` with IDs
- Graph `Question → Dataset → Query → Evidence → Finding → Conclusion` at `/investigations/{id}`
- Trust deterministic: `SQL ok + metric resolved + sample size + freshness` → HIGH/MEDIUM/LOW/INSUFFICIENT
- Insufficient mode: returns missing `customer_satisfaction` + suggested `DataRequirement`
