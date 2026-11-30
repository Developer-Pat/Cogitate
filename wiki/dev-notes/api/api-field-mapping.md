---
title: API Field Mapping
type: atlas-devnote
category: api
order: 2
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/api]
---

# API Field Mapping

Frontend↔backend field naming across the API: the request/response schemas, and the explicit transforms
in the frontend services.

## Rules

- **The Pydantic DTO is the contract.** Routers serialize with `XxxResponse.model_validate(orm)` (for
  example `AgentResponse` in `backend/app/api/v1/agents/router.py`); a response field whose name differs
  from its column is spelled out in the schema, so the schema — not the table — is what a caller reads.
- **Naming.** snake_case on the backend (DB and Pydantic). The frontend writes camelCase in its own types
  and applies **explicit** transforms per service. `apiClient` performs none: there is no global
  auto-transform, so a field that reads wrong is a missing transform in that service, not a client bug.
- **Authority.** `/openapi.json` is the source of truth for a response shape. The API atlas states
  endpoints; a field list belongs to the schema.
