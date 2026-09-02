# Data Lineage

- `GET /api/lineage/{dataset_id}` `app/routers/lineage.py:1` builds from real deps: `Dataset → Column → Metric (expression contains table) → Dashboard (widgets config) → Insight/Alert`
- Nodes `{id, type, label, parent}` + Edges `{from, to}`, UI `/lineage` with `GET /api/lineage/{id}` and graph
- Not manually invented, from `DatasetColumn`, `MetricDefinition`, `DashboardWidget`
