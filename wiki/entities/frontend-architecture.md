---
title: Frontend Architecture
type: atlas-entity
path: frontend/src/
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/entity, domain/entities]
---

# Frontend Architecture

## Overview

React + Vite + TypeScript. Client state in **Zustand** (v5) stores;
server state through **TanStack Query** (v5); routing with
**react-router-dom** (v7).

## Structure

- **pages/** — 46 page components (Dashboard, AgentInteraction,
  Sessions, ProviderDashboard, TestingDashboard, WikiViewer,
  Debugging, SystemConfigsPage, ExaChat…)
- **components/** — ui/ widgets, features/ (per-domain), settings/,
  forms/, help/, the feature trees (agentPanel, AgentProfiles,
  dashboard, history, logs), NotificationContainer, BuildModeSwitch
- **stores/** — 14 Zustand stores: agentProfilesStore, agentStore,
  cognitiveHubStore, macroSetsStore, messageStore, notificationStore,
  notificationConfigStore, promptHistoryStore, settingsStore,
  streamStore, syncQueueStore, systemStore, uiStore, userStore —
  plus two preference modules (testingSavePreference,
  workflowToastPreference)
- **services/** — API clients per domain (agentService,
  externalAgentService, ragService…), the failure/bus layer
  (notifyBus, eventBus, messagingFeed, offlineSyncQueue, outageGate),
  crossTab/ for the cross-tab channel, domain/ + domains/ clients
- **hooks/** — 44 hooks: useChatStreaming, useAgentSync,
  useUIStateBridge, useNotifications, useRunStream, useWorkflow*,
  useDomainSync, useSyncSchedule…
- **providers/** — QueryProvider (TanStack Query client) and
  CognitiveHubProvider (boot/hydrate — NOT a context provider; the
  Zustand store is the source of truth)
- **utils/** — wikiLinks (the ONE wikilink converter), buildMode,
  chatStateStorage, agentNameUtils…
- **config/routes.ts** — the route table (one source for paths, nav
  and page titles)

## Key patterns

- Zustand stores hold client state; components subscribe
  (see [[dev-notes/architecture/zustand-stores]]).
- TanStack Query holds server state, with mutations and
  invalidation per domain.
- **Failures go to `notifyBus`** — a service never imports a store or
  a logger to report a failure.
- Cross-tab state rides the `crossTab/` channel (origin-scoped, which
  is why development and production serve one port).
- Wikilinks render through `utils/wikiLinks.ts`, the same converter
  the wiki API mirrors.

## Routing table (config/routes.ts)

```
/  /setup  /logs  /history  /rag-index  /settings  /macros
/agents/templates  /analytics  /sessions  /messages
/providers  /providers/cloud  /providers/local  /providers/capabilities
/providers/:providerId/models  /provider-dashboard
/agent-interaction  /agent-integration  /agent-profiles  /exa
/workflow-templates  /workflow-execution  /workflow-automation
/workflow-products  /workflow-kinds  /products/:path
/tools  /toolkits  /toolkits/:collectionId  /toolboxes
/toolboxes/:collectionId  /tool-collections/:collectionId
/collections  /collections/:collectionId  /components
/teams  /teams/:teamId  /skills  /images  /sounds  /speech
/docs/*  /wiki/*  /cognitive-pipeline  /testing-dashboard
/debugging  /trash  /notifications-config  /system-configs
/local-services  *  (not-found)
```

## Component tree

The UI atlas documents the full tree (pages → components by feature
area): see [[atlas/ui/UI Atlas|UI Atlas]] — pages (47), components
(grouped by feature: agentInteraction, workflows, providers,
cognitive, collections, debugging, tools, teams, monitoring,
history, logs, sessions, testing, forms, ui), hooks (34), stores
(15), services (16).
