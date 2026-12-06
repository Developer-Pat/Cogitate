---
title: swapHandoff
type: atlas-service
path: frontend/src/services/domains/providers/swapHandoff.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# swapHandoff

**Path**: `frontend/src/services/domains/providers/swapHandoff.ts`
**Type**: module of four exported functions over one `localStorage` key — no class, no HTTP
**Last Updated**: 2026-12-06

## Purpose

The local-model swap's handoff. The two halves of a swap live in **different browser tabs**, so the page that
asks cannot call the surface that acts:

- the **Local Providers page** authorizes the tradeoff and queues a request;
- the **Exa chat tab** picks it up and surfaces it as a confirmable message — **nothing auto-fires**; the user
  sends it to Exa themselves.

Transport is `localStorage` under the key **`cogitate-swap-request`** plus the cross-tab `storage` event. The
in-memory event bus cannot reach another tab, which is why this is storage and not a bus publish. A queued
request is a **single-use** value: the Exa tab reads and clears it on mount, and also listens for the storage
event (which fires in every OTHER tab when this one writes).

## Exported API

| Function | Direction | Behaviour |
|---|---|---|
| `queueSwapRequest(req)` | page → storage | writes `{ text, label, queuedAt }`; a full/blocked store is swallowed — the user can still ask by hand |
| `peekSwapRequest()` | tab reads | returns the queued request without clearing it (the storage-event handler) |
| `consumeSwapRequest()` | tab takes | returns AND clears it — the mount path, so a request is delivered once |
| `composeSwapRequestText(daemonName, runningOwner[])` | page | the runbook sentence the chat should send |

`composeSwapRequestText` names the tradeoff explicitly: with a running owner it asks to **stop** those and
start the target, then verify against the occupancy endpoint and report the new state; with nothing running it
asks only for the start. The "verify and report" clause is part of the text, so the agent's answer is checked
rather than assumed.

## Dependencies

None — no `apiClient`, no imports. Browser `localStorage` only.

## Usage Example

```tsx
// the local page, after the user authorizes
queueSwapRequest({ text: composeSwapRequestText(target.display_name, occupancy?.running ?? []), label: 'Swap', queuedAt: Date.now() })

// the Exa tab, on mount
const req = peekSwapRequest()
if (req) { consumeSwapRequest() /* …surface it as a confirmable message */ }
```

## Related

- `frontend/src/pages/LocalProviders.tsx` — the write side (`queueSwapRequest`, `composeSwapRequestText`)
- `frontend/src/pages/ExaChat.tsx` — the read side (`peekSwapRequest`, `consumeSwapRequest`)
- `frontend/src/components/features/agentInteraction/useCommandBox.ts` — reads a different cross-tab slot; its
  comment points here to say the swap queue is **not** the command queue
- [[atlas/ui/services/domains/providers/occupancyService|occupancyService]] — the read that tells the user a
  swap is needed
- [[atlas/ui/services/domains/providers/Providers Index|domains/providers]]

## Deprecation / Obsolete Notes

Active — two page consumers, no deprecation markers. The storage key is hardcoded in this module; nothing else
writes it.
