---
title: Tab Services
type: atlas-devnote
category: frontend
order: 6
confidence: high
tags: [type/dev-notes, domain/frontend, domain/external-agent]
---

# Tab Services

The frontend's cross-tab layer (`frontend/src/services/crossTab/`):
one BroadcastChannel harness + the navigation service (the simple
new-tab model).

## The harness — `crossTab.ts`

The singleton `BroadcastChannel('cogitate-tabs')` wrapper. One
channel, same-origin only, no server. Two message kinds: `notify`
(the message center's cross-tab writes; the registry/focus machinery
and the session-context service were removed by design — the
session-context transport went with the engage-flow deletion on
2026-09-04) and `reload` (the frontend mode switch's coordinated
reload, below). `BroadcastChannel` never delivers a message to the
tab that posted it, and never replays it to a tab that was suspended.

## The coordinated reload — `crossTabReloadReceiver.ts`

The frontend mode switch (the Dashboard button, or
`./cogitate.sh mode`) swaps the build on the same origin. When the
initiating tab sees the new build serving, it posts a `reload`
message (`publishReload('mode-switch')`) and reloads itself; every
other open tab hears it in `enableCrossTabReloadReceiver` (mounted at
the app boot beside the notify receiver) and reloads — at most once
per mount, so a duplicate signal cannot double-navigate. The initiator
does not hear its own message, so there is no loop.

**The asleep-tab net.** A tab that was suspended misses the message,
and a switch made from the terminal posts none. `BuildChangeBanner`
(app-wide, mounted in `App.tsx`) covers both: on mount and on
`visibilitychange`→visible / `window.focus` it compares the entry
module the server serves (`fetchServedEntry`) with the one this page
was loaded from, and raises its "New Build Available!" banner;
**Reload** is a plain reload, so the sign-in and the persisted stores
survive.

## The navigation service — `navigationService.ts`

The simple model (the design decision: the app is a SPA; the
browser's tabs are the navigation). `navigateTo(app)` opens the
destination via `window.open` — the current tab is never touched.
The destinations: exa `/exa`, messages `/messages`, sessions
`/sessions`, agent-chat `/agent-interaction`, wiki `/wiki`.

The consumers:
- The **Exa-button** (the AgentInteraction's header, the icon-
  button) — opens the Exa Agent page (a PLAIN open since 2026-09-04
  — no session-context hand-off; the engage-flow was deprecated as
  too clunky).
- The **message-buttons** (the AgentInteraction + the ExaChat
  headers) — open the Message Center.

## The rejected experiment (the record)

The smart-tab orchestration (the presence-registry, the heartbeat,
the cross-tab focus-switch) was built and removed: the broadcast
route-switch rewrote every tab's page, the browser's focus-policy
is best-effort, and the multi-tab ambiguity isn't worth the
maintenance. The record lives in the author's untracked notes.

## The removed session-context service (the record)

`sessionContextService.ts` (the inter-tab engage-context — the
agent-chat's active session published for the Exa side) was deleted
on 2026-09-04 with the engage-flow it fed: the agent-chat's Exa
button now just opens the Exa page, and the Exa page's
"Engaging from" banner + Diagnose button were removed root-and-
branch (the user's call — no context transfer needed).

## Related

- [[dev-notes/frontend/navigation-routing|Navigation & Routing]]
- [[dev-notes/external-agent/capabilities|Exa Capabilities]]
