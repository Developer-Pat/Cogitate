---
title: Services Map
type: atlas-api
path: backend/app/domain/
category: api-atlas
order: 1
confidence: medium
updated: 2026-08-07
tags: [type/api, domain/services, status/active]
---

# Services Map — the application's service-oriented architecture

The backend is organized as **domain services** under
`backend/app/domain/<area>/`. Each service owns a slice of
business logic and is called by the API routers (thin) and by
other services. This map shows the services, their responsibilities,
and how they call each other.

## Service families

- [[atlas/services/providers|Providers]] — LLM provider config,
  completion, model discovery/cache, usage, keys
- [[atlas/services/agents|Agents]] — agent CRUD, templates,
  provisioning, registry
- [[atlas/services/tools|Tools]] — tool registry, execution,
  permissions, builtin tool handlers
- [[atlas/services/workflows|Workflows]] — execution, routing,
  triggers, approvals, compositions, versioning, ab-testing
- [[atlas/services/cognitive|Cognitive]] — profiles, memory,
  vectors
- [[atlas/services/platform|Platform]] — sessions, chat, logs,
  macros, collections, settings, analytics, rag, runtime-config

## Module-level pages

A family page is a TABLE over a folder. When one module earns a page of its own — a browser with its own
transport and credentials rule, a discovery path that feeds the cache — the page lives in a subfolder named for
the family:

```
atlas/services/<family>/<ModuleName>.md      e.g. atlas/services/providers/providerDiscoveryService.md
```

A leaf carries `type: atlas-api` and a `path:` naming ONE module file (never a folder); the family page links it
from its Services table and its Related block. A page documents its subject where the subject lives — a backend
module is never filed under `atlas/ui/`.

## The calling pattern

```
API routers (thin) → domain services (business logic)
                     → other domain services (cross-cutting)
                     → infrastructure (DB, vector stores, .env)
```

- **Providers** is the most-depended-on family (completion +
  usage power chat, agents, tools)
- **Agents** depends on providers (model resolution) + tools
  (permissions)
- **Workflows** orchestrates agents + tools + providers
- **Tools** execution depends on providers (LLM calls) + agents
  (permissions)

## Status

**ACTIVE** — the service layer is the app's backbone.
