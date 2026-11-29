---
title: Zustand Store Patterns (FE↔BE)
type: atlas-devnote
path: frontend/src/stores/ + frontend/eslint-plugin-store-usage.js
category: architecture
order: 1
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/dev-notes, domain/architecture]
---

# Zustand Store Patterns (FE↔BE)

## Why this is a dev-note

Zustand stores are **architectural**: they are frontend state with backend backing, and one of them —
the Cognitive Hub store — is the source of truth for agent state while its provider component only
boots and hydrates it. The FE/BE split between dev-notes and the UI Atlas is still decided per topic;
this page covers the patterns.

## The hub and its slices

`cognitiveHubStore` is the composed store. Three of the modules beside it are its **slices** — the
agent list/current, the chat stream, and the offline sync queue — and the ESLint rules below exist
because importing a slice *next to* the hub duplicates the same state in two places:

```mermaid
flowchart TD
    H["cognitiveHubStore<br/>(the hub)"]
    H --> A["agent slice<br/>agentStore.ts"]
    H --> S["stream slice<br/>streamStore.ts"]
    H --> Q["sync queue slice<br/>syncQueueStore.ts"]
    A -.->|"importing both<br/>is an ESLint error"| H
```

## Store catalogue (frontend/src/stores/)

Fourteen store modules, plus two preference modules
(`testingSavePreference`, `workflowToastPreference`) that hold a setting rather than state.

| store | what it holds |
|---|---|
| `cognitiveHubStore` | the hub — agent state, composed from its slices |
| `agentStore` | the agent slice: list, current agent |
| `streamStore` | the stream slice: chat chunks, status, error |
| `syncQueueStore` | the sync slice: the offline queue |
| `agentProfilesStore` | the profiles page: sidebar collapse, view mode, selected team/profile |
| `macroSetsStore` | macro sets and meta topics (surface-scoped F/A keys) |
| `messageStore` | the Message Center feed: messages, read marks, tombstones |
| `notificationStore` | toasts — payloads carry the source (`exa` vs `app`) |
| `notificationConfigStore` | notification preferences, shared by the Sounds page and the toast audio |
| `promptHistoryStore` | prompt history: add, remove, clear |
| `settingsStore` | settings, with load / update / reset / sync-to-backend |
| `systemStore` | system health state |
| `uiStore` | UI state (sidebar collapse and its neighbours) |
| `userStore` | the user / db-user key state |

**Deprecated, and enforced as such:** `useAppStore` and `useAppActions` → `notificationStore`;
`useAgentStore` → `cognitiveHubStore`.

## The ESLint plugin

`frontend/eslint-plugin-store-usage.js`, wired in `frontend/eslint.config.js`, carries three rules:

| rule | level | what it stops |
|---|---|---|
| `store-usage/no-deprecated-stores` | error | importing `useAppStore` / `useAppActions` / `useAgentStore` |
| `store-usage/no-dual-agent-store` | error | importing `cognitiveHubStore` **and** `agentStore` in one file — two copies of the same state |
| `store-usage/prefer-cognitive-hub-for-agent-state` | warn | reading agent state from a narrower store when the hub owns it |

## FE ↔ BE flow

Stores hydrate through the domain services (`services/domain/*`) over REST; server state is
TanStack Query's, and a store holds what the UI needs to stay coherent between fetches. A failure
never travels from a service into a store to be reported — it goes to `notifyBus`, which the toast
layer subscribes to.
