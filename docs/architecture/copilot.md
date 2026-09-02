# Architecture — Copilot

```mermaid
flowchart TD
    User --> Copilot[Global Cmd+J]
    Copilot --> Context[AIContext Assembly]
    Context --> Agent[AgentOrchestrator]
    Agent --> SQLSecurity[SQLGlot AST]
    SQLSecurity --> DB[(Postgres+pgvector)]
    Agent --> Analytics[Deterministic Python]
    Analytics --> Evidence[Evidence Graph]
    Evidence --> Insight
    Insight --> Recommendation
```

- `POST /api/copilot/context` assembles tenant-scoped context
- `POST /api/copilot/chat` enriches prompt + delegates to `AgentOrchestrator.run` + adds trust score
