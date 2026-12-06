---
title: exaSocketPolicy
type: atlas-service
path: frontend/src/services/exaSocketPolicy.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# exaSocketPolicy

**Path**: `frontend/src/services/exaSocketPolicy.ts`
**Type**: service — two pure functions; no state, no instance, no imports

## Purpose

The reconnect rule the Exa surfaces share, extracted so both sockets obey it. The problem it pins: the backend
answers a **switched-off Exa** with `{type:'status', status:'inactive'}` and then closes the socket. A plain
reconnect-on-close handler therefore talks to a gate that refuses it every time — one sentence became a toast per
attempt, and because `onopen` reset the backoff counter the attempts came once a second.

The two rules, both expressed here and nowhere else:

- **`inactive` is a state, not a blip.** The socket stops for good; the surface renders the state and may say it
  once.
- **The backoff counter resets only when the server says `ready`.** A socket that opens and immediately dies must
  still back off.

## Exported API

```typescript
backoffDelay(attempt: number, capMs = 30000): number          // min(cap, 1000 · 2^attempt)

shouldReconnectOnClose(facts: { disposed: boolean; inactive: boolean }): boolean
```

## Data Flow / Notes

- **`shouldReconnectOnClose` is a two-clause refusal**: `false` when the component disposed (unmounted, or the
  effect re-ran) and `false` when the server's last word was `inactive`. Everything else reconnects.
- **The caller owns the counter.** This module returns a delay for an attempt number; it does not track attempts,
  schedule timers or reset anything. The reset-on-`ready` rule lives in each surface — this function cannot
  enforce it.
- **The cap is per-caller.** `AgentPanel` passes 15000, `ExaChat` takes the 30 s default, so the two surfaces
  back off at different rates by design.
- **No imports** — pure arithmetic and a boolean, so both surfaces can use it without a dependency edge.

## Consumers

Two, both Exa's own sockets: `pages/ExaChat.tsx` (default cap) and `components/agentPanel/AgentPanel.tsx`
(capped at 15 s).

## Usage Example

```ts
if (shouldReconnectOnClose({ disposed, inactive: exaInactiveRef.current })) {
  const delay = backoffDelay(reconnectAttemptRef.current)
  // …schedule the reconnect; reset the counter only when the server says `ready`
}
```

## Related

- [[atlas/ui/services/externalAgentService|externalAgentService]] — the HTTP half of the same agent surface
- [[atlas/ui/services/sseClient|sseClient]] — the frontend's other retry policy, and deliberately not this one: it
  retries a fixed interval with no notion of a terminal `inactive`
- `frontend/src/pages/ExaChat.tsx`, `frontend/src/components/agentPanel/AgentPanel.tsx` — the two sockets

## Deprecation / Obsolete Notes

Active — two consumers, one rule; the module exists so the rule cannot drift between them.
