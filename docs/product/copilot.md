# Copilot — Global AI Assistant (Cmd+J)

## Purpose
Persistent assistant on every page, knows current dataset, dashboard, filters, metrics, alerts, insights, role.

## Context Model
```
AIContext { organization, user, page, dataset, filters, metrics, recent_analyses, alerts, insights, permissions, conversation }
```
Tenant-scoped, dynamically assembled `POST /api/copilot/context`.

## Workspace `/copilot`
`Context(4) | Conversation(8)` — dataset/metrics/alerts/filters left, chat right, trust score + evidence graph.

## Security
Never sends unauthorized org data, respects RBAC, prompt injection treated as data.
