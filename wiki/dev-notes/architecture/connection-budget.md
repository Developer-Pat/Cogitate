---
title: The Connection Budget
type: atlas-devnote
path: frontend/src/services/messagingFeed.ts + frontend/src/services/uiStateBridge.ts
category: architecture
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/dev-notes, domain/architecture]
---

# The Connection Budget

The browser caps ~6 simultaneous HTTP/1.1 connections per host. Every Cogitate tab holds long-lived
streams that never free their slot, so a second tab plus a heavy page's data fetches queue behind them
— the page spins forever with zero console errors. This note records the fix that shipped (the
visibility gate) and the design for the rest (the owner-tab relay), so the second can be built on the
first's structure.

## The inventory — what holds connections, per tab

| stream | transport | scope | idle? |
|---|---|---|---|
| `messagingFeed` (`/api/v1/messaging/stream`) | fetch-SSE | every tab, app-lifetime (notify + agent/macro/session sync) | **idle** — held open waiting for events |
| `uiStateBridge` (`/api/v1/agent-chat/ws`) | WebSocket | every tab, app-lifetime (route/sidebar/theme/active-session sync) | **idle** — held open waiting for state |
| chat reply stream (`StreamingService`) | fetch-SSE | page-lifetime, only WHILE a reply streams | **active work** — never idle |
| Exa surfaces (chat/consult/schedule) | WebSocket | page-only | active while in use |
| trace viewer, log tail, live monitoring | WS / EventSource | page-only | active while in use |

Baseline: **two idle streams per open tab.** Two tabs is four, plus the active tab's page fetches —
the budget blows, and the failure is silent.

## Fix A — the visibility gate (implemented)

**The rule.** The idle app-level streams are held only while their tab is the document the user is
looking at. A hidden tab closes them; focusing the tab reconnects them.

**The chat exemption.** Any connection actively doing work is exempt. A reply stream is a fetch that
exists only while a reply is streaming, and the browser keeps in-flight fetches alive in background
tabs — so Bob's reply completes whether the user is watching or not. The gate must therefore be
"close the IDLE streams on `visibilitychange` → hidden, reopen on visible", never a blanket abort.

**What a hidden tab loses, and why that is acceptable:** its toasts (invisible anyway), its real-time
sync (recovered by the react-query refetch on window focus) and its UI-state push (re-synced on
reconnect).

**How it is built** — two thin wrappers, no new machinery:

| file | what it does |
|---|---|
| `services/messagingFeed.ts` | `ensureVisibilityGate()` listens for `visibilitychange`: `disconnectMessaging()` on hidden, `reconnectAndOpen()` on visible. The topic union (`topicGroups`) survives the close, so the reopened feed asks for the same topics. |
| `services/uiStateBridge.ts` | the same gate on the WebSocket: a hidden tab disconnects deliberately (no reconnect loop), a visible one reconnects and re-syncs. |

Both services already carried reconnect/backoff engines, which is why the gate is a wrapper rather
than a subsystem.

## Fix B — the owner-tab relay (the future arc)

One tab owns the live connections; every other tab holds **zero** live connections and receives
events from the owner over `BroadcastChannel`. Every tab stays real-time, including background ones.

Groundwork already in the codebase: `enableCrossTabNotifyReceiver()` (`App.tsx`), the cross-window
session and macro sync (`useSessionSync` / `useMacroSync`), and the feed's topic-union design — one
connection, one union of topics — which is exactly the shape an owner would aggregate.

What B must still solve, and has not:

- **ownership election** (which tab is the owner) and crash handover;
- **topic aggregation across tabs** (each tab's add/remove topics must reach the owner);
- **the chat exemption carried** — the owner relays the IDLE streams only; a reply stream stays
  tab-local, because relaying tokens through BroadcastChannel would add latency to the one thing that
  needs none;
- B builds on A: the visible tab is the natural owner, so the visibility gate becomes the lease signal.

## The rule that must not drift

The gate exists for idle streams. The moment it is applied to a connection that is doing work — a
reply stream, an upload — the visible symptom changes from "a second tab is slow" to "replies die when
you switch apps", and it will be blamed on the model.
