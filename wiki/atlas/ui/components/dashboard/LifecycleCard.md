---
title: LifecycleCard
type: atlas-component
path: frontend/src/components/dashboard/LifecycleCard.tsx
confidence: high
updated: 2026-12-17
verified: 2026-12-17
tags: [type/component, domain/atlas-ui]
---

# LifecycleCard

**Path**: `frontend/src/components/dashboard/LifecycleCard.tsx`

## Purpose

The application-lifecycle surface: **Stop** and **Restart** buttons, and the record of how the last
run ended. The button produces the thing the card reports, so the two sit together — which is what
makes an unclean exit visible instead of buried in a log.

No props.

## The exit record

`lifecycleService.getLastShutdown()` returns `LastShutdown | null`; the card reads `last.state` into
one of four renderings:

| state | Label | Tone | What it claims |
|---|---|---|---|
| `clean` | Clean exit | `text-success` | the last instance shut down completely and abandoned nothing |
| `unclean` | Died mid-shutdown | `text-error` | it began shutting down and never finished |
| `running` | Died while running | `text-warning` | it was up and never began to shut down — killed, crashed, or the machine went down |
| `none` | No record | `text-readout` | nothing — a first run and a wiped store look identical here |

The record's `reason` renders in mono beside the label, and a non-empty `abandoned` list renders
beneath it in warning tone ("Abandoned: …"). A failed read is **not** `none`: the card says
"Last exit: unavailable — the record could not be read", because presenting a read failure as "no
record" would be the lie the mechanism exists to prevent.

## The buttons and the confirm

Stop (`btn-outline btn-error`) and Restart (`btn-outline btn-warning`) open a plain confirm; neither
is the typed-name gate, since a shutdown is recoverable. The confirm panel states what stops and what
happens to this page, and that the exit is recorded either way.

The confirm is the shared `ui/Modal` shell — a native `<dialog>` + `showModal()`, the
`--dialog-width-sm` token (500), with Escape, focus containment and the top layer from the browser.

## The request that kills its own connection

When the app stops, the request that stopped it dies with it, so the connection drops and no reply
arrives. That is **success**: `lifecycleService` resolves with `dropped: true`, and the card raises an
info toast — "Stopping Cogitate" / "Restarting Cogitate" — saying the launcher is handling it and the
page will stop responding. It never raises an error toast, and it deliberately keeps `busy` set so the
button keeps its spinner while the page goes away.

## The copy names who owns the process

The card also reads `healthService.getSystemStatus()` → `managed_by`. When it is `"systemd"` (the app
runs as `cogitate.service`) the Stop confirm reads "Start them again with: sudo systemctl start
cogitate." and the toast says the **service** is stopping the application / handling it; otherwise
(or when the read fails) the copy keeps the launcher wording — `./cogitate.sh start`, "the launcher".
Served by [[atlas/api/routers/system|System — API]]; the rule is
[[dev-notes/lifecycle/service|Running as a Service]].

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `lifecycleService` | service (`@/services/domains/system/lifecycleService`) | `getLastShutdown()`, `stop()`, `restart()`; `LastShutdown` type |
| `healthService` | service (`@/services/domains/system/healthService`) | `getSystemStatus()` → `managed_by` for the service/launcher copy |
| `useNotificationStore` | store (`@/stores/notificationStore`) | `addNotification` for the in-flight toast |
| DaisyUI `tooltip` + `data-tip` | CSS | Header tip and both button tips (inline, not `ui/Tooltip`) |

## Consumers

- [[atlas/ui/pages/Dashboard|Dashboard]] — rendered in the page's lower grid.

## Related

- [[atlas/ui/components/ui/Modal|Modal]] — the shell the confirm renders in.
- [[atlas/ui/components/dashboard/Dashboard Index|Components — dashboard]] — the area index.
