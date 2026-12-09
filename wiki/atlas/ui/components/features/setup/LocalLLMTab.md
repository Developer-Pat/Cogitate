---
title: LocalLLMTab
type: atlas-component
path: frontend/src/components/features/setup/LocalLLMTab.tsx
confidence: high
updated: 2026-12-09
verified: 2026-12-09
tags: [type/component, domain/atlas-ui]
---
# LocalLLMTab

**Path**: `frontend/src/components/features/setup/LocalLLMTab.tsx`
**Type**: presentational + local state; renders on the Setup page's `local` tab

## Purpose

The first-run local door, as a RESULT rather than instructions: what local servers answer on this
machine, the models each lists, one press that makes one of them the install's model, and a typed
address for a server on another box.

## States it renders

`GET /api/v1/providers/local/discover` answers with one candidate per address dialled, and the tab
renders each as itself — the four honest states, no invented fifth:

| The read says | The tab says |
|---|---|
| `state: "healthy"`, `models: [...]` | **Answered**, plus a picker whose options are the server's own names and a **Use this model** press |
| `state: "healthy"`, `models: []` | **Answered** and "the server is running, but it lists no models yet" — no picker, no adoption |
| `state: "down"` | **No answer** at that address — a stopped server is a choice, not an alert |
| every candidate down | **Nothing answered on this machine**, plus the two default addresses and how to start one |
| the read failed | a warning that the check did not answer — never "nothing answered" |

`configured_as` on a candidate becomes a line naming the row already at that address: adopting there
chooses a model for that row instead of offering a duplicate.

A candidate with `source: "typed"` carries the **you typed this** badge: the read appends the typed
address beside the loopback defaults, and the tab says which one it went and asked.

## The adopt press

`POST /api/v1/providers/local/adopt` with `{provider_type, base_url, model}` — the one write path
(`domain/providers/adoption.py`), so the provider row, every enabled `llm` chain, the install default
and the shipped agents all follow. The response carries the re-measured readiness and a log; the tab
prints the log, toasts the outcome, re-reads the discovery, and calls `onApplied(ready)` so the host
page re-reads its own verdict.

## The LAN half

A type select (`ollama` / `llama.cpp`) and one address field. Submitting dials the read with
`?base_url=&provider_type=`, so what that server serves is shown **before** anything is written.
An address without a scheme is refused client-side (the endpoint refuses it too).

## Copy

Two separate facts, in the design's words (`local/first-run-door/design.md` §3): a local model answers
chat while the tool-using paths need a model that can hold a tool contract (`strong` vs `grab bag`);
and **Exa is unaffected** — it runs as an external agent over ACP on its own model. The copy names
the protocol, never a runtime: Exa's agent is configurable, and Hermes is only today's default.

## Props

```typescript
interface LocalLLMTabProps {
  onApplied?: (ready: boolean) => void;   // called after a successful adopt or a hand-added provider
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `services/domains/providers/discoveryService` | Service | `discoverLocal`, `adoptLocalModel`, `providerTypeLabel` |
| `components/features/providers/ProviderConfigModal` | Component | "Add a local provider by hand" — opened with `initial` from the dialled candidate |
| `hooks/useProviderConfig` | Hook | the hand-add form's save |
| `stores/notificationStore`, `services/frontendLoggingService` | Store / service | the outcome toast, and the funnel entry on failure |

## Related

- [[atlas/ui/pages/SetupPage|SetupPage]] — the host; the `local` tab renders this and re-reads its
  readiness through `onApplied`
- [[atlas/ui/services/domains/providers/discoveryService|discoveryService]] — the read + the press
- [[atlas/ui/services/domains/providers/occupancyService|occupancyService]] — the ROW-based read behind
  the Local Providers page; this tab reads the rowless one

## Tests

`src/components/features/setup/__tests__/LocalLLMTab.test.tsx` — the four states, the server's own
model list, the adopted payload, `configured_as`, the typed candidate, and a failed probe.
