---
title: Services — Platform
type: atlas-api
path: backend/app/domain/sessions/ + backend/app/domain/chat/ + backend/app/domain/title/ + backend/app/domain/logs/ + backend/app/domain/macros/ + backend/app/domain/collections/ + backend/app/domain/analytics/ + backend/app/domain/rag/ + backend/app/domain/settings/ + backend/app/domain/runtime_config/
category: api-atlas
order: 7
confidence: medium
updated: 2026-08-07
tags: [type/api, domain/services, status/active]
---

# Platform Services

The platform domain owns the everyday services: sessions, chat,
logs, macros, collections, settings, analytics, rag, runtime
config, titles.

## Services

| Service | Responsibility |
|---------|---------------|
| `SessionService` | Chat session lifecycle |
| `ChatService` | Chat business logic (stream, delegate, completions) |
| `TitleService` | Auto session-title generation |
| `LogService` | Log DB operations + stats |
| `AgentMacroService` | Macro sets + meta-topics |
| `MacroExportService` / `MacroBackupService` | Export/import/backup |
| `CollectionService` | Collections + items |
| `SettingsService` | User settings |
| `AnalyticsService` | Cost/performance/usage analytics |
| `RagIngestService` | Wiki/entities + dev-notes ingestion |
| `RuntimeConfigService` | Per-session runtime config |
| `CmnResolver` | Resolves CMN addresses to DB ids |

## Dependencies (mermaid)

```mermaid
flowchart LR
    API[Platform API routers] --> Sess[SessionService]
    API --> Chat[ChatService]
    Chat --> PComp[ProviderCompletionService]
    Chat --> Sess
    API --> Log[LogService]
    API --> Macro[AgentMacroService]
    API --> Coll[CollectionService]
    API --> Set[SettingsService]
    API --> Ana[AnalyticsService]
    API --> Rag[RagIngestService]
    Rag --> Vec[Vector Stores]
    API --> RT[RuntimeConfigService]
    API --> Title[TitleService]
```

## Status

**ACTIVE** — everyday services.

## Related

- [[atlas/api/routers/sessions|Sessions API]]
- [[atlas/api/routers/chat|Chat API]]
- [[atlas/api/routers/rag|RAG API]]
