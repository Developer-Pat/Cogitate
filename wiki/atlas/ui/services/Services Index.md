---
title: Services Index
type: atlas-index
path: frontend/src/services
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/index, domain/atlas-ui]
---

# Services Index

The frontend services — the API clients and domain services that connect the UI to the backend. The root modules
below are cross-cutting infrastructure; the per-domain services live one index deeper under `domain/` and
`domains/`.

## The shape of the root fold

**One HTTP client, one store, two leaf modules.** `apiClient` is the only transport for ordinary requests;
`sseClient` serves the three streams that need no body; `uiStateBridge` is the app's one WebSocket. The logging
pair (`frontendLoggingService` → `logsService` → `logStoreInstance`) is layered so that nothing forms a cycle,
and the two leaves that make the layering possible — [[atlas/ui/services/notifyBus|notifyBus]] and
[[atlas/ui/services/outageGate|outageGate]] — import nothing at all.

## Inventory

- [[atlas/ui/services/agentService|agentService (root)]] — superseded; the barrel's `legacyAgentService`, no consumers
- [[atlas/ui/services/apiClient|apiClient]] — the one HTTP client and the `API_BASE_URL` locator
- [[atlas/ui/services/appNavigation|appNavigation]] — the "take me there" resolver and command verbs
- [[atlas/ui/services/externalAgentService|externalAgentService]] — the Exa agent's surface
- [[atlas/ui/services/frontendLoggingService|Frontend Logging Service]] — the logging funnel (floor, limiter, queue)
- [[atlas/ui/services/logStoreInstance|logStoreInstance]] — the in-memory log buffer both logging services share
- [[atlas/ui/services/logsService|Logs Service]] — the file-based log reads and the batch transport
- [[atlas/ui/services/navHistory|navHistory]] — the command box's shortcut list
- [[atlas/ui/services/notifyBus|notifyBus]] — the toast/log edge under the client (leaf)
- [[atlas/ui/services/offlineSyncQueue|offlineSyncQueue]] — the retry timer for pending messages
- [[atlas/ui/services/outageGate|outageGate]] — the one-announcement-per-outage latch (leaf)
- [[atlas/ui/services/ragService|ragService]] — the RAG index client
- [[atlas/ui/services/sessionSyncService|Session Sync Service]] — the sessions and messages client
- [[atlas/ui/services/sseClient|sseClient]] — the `EventSource` wrapper and its four factories
- [[atlas/ui/services/uiStateBridge|UIStateBridge]] — the UI-state WebSocket
- [[atlas/ui/services/userSettingsService|userSettingsService]] — settings persistence

## Not yet documented

Nine modules in this folder have no page: `eventBus`, `exaSocketPolicy`, `focusContract`, `messagingFeed`,
`readinessService`, `skillAssetService`, `sttService`, `ttsService`, `workflowKindsService`. (`index.ts` is the
barrel and has none by design.)

## Removed

- [[atlas/ui/services/runtimeConfigService|runtimeConfigService]] — the session-override client; its only caller
  (`QuickSettingsPanel`) was removed too. The API is live; only the frontend client is gone.

## Directories

- **domain/** — [[atlas/ui/services/domain/Domain Index|domain/]] — the per-domain API clients
- **domains/** — [[atlas/ui/services/domains/Domains Index|domains/]] — the same, grouped by backend domain
