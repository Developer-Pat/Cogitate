---
title: Onboarding Patterns
type: atlas-devnote
category: onboarding
order: 1
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/onboarding]
---

# Onboarding Patterns

The patterns a new developer meets in every part of this codebase. Each line names the shape and where
to look for an example.

## Frontend

- **Hooks own interaction.** Feature hooks (`useAgentInteraction`, `useChatStreaming`,
  `useSessionManagement`, `useUIStateBridge`) turn UI events into service calls and service callbacks
  into state; components render what the hook returns.
- **Zustand for client state**, TanStack Query for server state and mutations (see
  [[dev-notes/architecture/zustand-stores|Zustand Stores]]).
- **Services are the only network layer.** Root services in `frontend/src/services/` (client, SSE, bus,
  navigation); per-area wrappers under `services/domains/<area>/`, with the older flat
  `services/domain/` still the home of the chat stream orchestrator.
- **Layering** — pages → feature components → hooks → services → `apiClient`. A page never fetches.

## Backend

- **Thin routers, fat services.** `api/v1/*` validates and delegates; the rules live in
  `app/domain/<area>/services.py`.
- **Injection, not singletons** — `Depends(get_db_session)` / `Depends(get_documents_session)` for
  sessions; `get_app_settings()` for settings; `get_cache_service()` for the cache.
- **Pydantic at the boundary** — request/response models come from the area's `schemas.py`.
- **Strategy for pluggables** — an ABC interface → a registry → a `create_default_registry()` factory
  (the cognitive pipeline is the canonical example). See
  [[entities/backend-architecture|Backend Architecture]].

## UI system

DaisyUI components (btn, card, modal, table, toggle) over Tailwind v4, with the prose typography
plugin for rendered Markdown. The theme is a `data-theme` attribute on the root; components read the
theme's semantic tokens rather than hardcoding colours. The component inventory is the UI Atlas.
