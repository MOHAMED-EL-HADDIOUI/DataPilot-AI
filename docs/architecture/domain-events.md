# Domain Events (Event Bus)

- Events: `RevenueChanged`, `AlertTriggered`, `InvestigationCompleted`, `InsightCreated`, `RecommendationCreated`, `DecisionCreated`, `GoalAtRisk`, `DataQualityDegraded`, `SchemaChanged`
- Decoupled via `app/tasks` and API, no circular deps
- Audit: `alert.create`, `brief.create`, `analysis.save` in `AuditLog`
