---
title: BuildModeSwitch
type: atlas-component
path: frontend/src/components/BuildModeSwitch.tsx
confidence: high
updated: 2026-12-15
verified: 2026-12-15
tags: [type/component, domain/atlas-ui]
---
# BuildModeSwitch

**Path**: `frontend/src/components/BuildModeSwitch.tsx`

## Purpose

The Dashboard control that moves the frontend between its two builds. The app **requests**, the
launcher **acts**: `modeService.switchTo(target)` → `POST /api/v1/system/mode`, and `cogitate.sh
mode <mode>` does the build/stop/start sequence, because a web request cannot outlive the server it
is cycling.

The switch keeps the **same port**. The auth token, the persisted stores and the cross-tab channel
are origin-scoped, so a second port would sign the user out and sever tab coordination. Switching
**to** production builds first and swaps the server only if that build succeeds, so a failed build
leaves the running app untouched.

The target is derived from the build itself: `import.meta.env.DEV ? 'production' : 'development'`.
The button only names where it is going; the badge beside it reports where the app is.

## The four phases

| Phase | UI |
|---|---|
| `idle` | the button alone — `btn btn-xs btn-outline` |
| `confirming` | `Switch to production?` / `Switch to development?`, the consequence (same address, still signed in, history kept), ~1 min for a production rebuild, Cancel / confirm |
| `switching` | `Switching to <target>…` with a spinner; the backdrop cannot be clicked away |
| `timeout` | `Still not back` after `SWITCH_TIMEOUT_MS`, with Close and Reload |

The dialog is the house shell ([[atlas/ui/components/ui/Modal|Modal]]) at
`--dialog-width-md`, rendered only while a phase other than `idle` is active — mounted is open.
Escape and the backdrop close it, EXCEPT while `switching`: the page is mid-cycle, so `onClose` is a
no-op in that phase.

## How the switch is detected as landed

**Not by polling the mode record.** The launcher writes the mode file **before** the new server
binds, so a client that trusted it would reload into the OLD build. Instead the component watches
the **entry module the server actually serves** — the first module script with a `src`:
`/@vite/client` on the dev server (Vite injects it first), `/assets/index.HASH.js` in production:

1. capture the running page's entry (`entryFromDocument(document)`) before requesting;
2. request the switch;
3. fetch `/` with `cache: 'no-store'` every **2 s** (`fetchServedEntry()`) and compare
   `entryFromHtml(html)` with the captured entry — a fetch failure is expected while the
   frontend is down and is skipped;
4. **announce the landed switch to the other tabs** (`crossTab.publishReload('mode-switch')`)
   and reload this page, or show the timeout phase at the 5-minute deadline.

## The coordinated reload (Phase C)

The `reload` message on the `cogitate-tabs` `BroadcastChannel` reloads every other open tab
(`services/crossTab/crossTabReloadReceiver.ts`, mounted at the app boot). `BroadcastChannel`
never delivers to the posting tab, so this tab reloads itself and cannot hear its own
signal — no loop. A tab that missed the message (suspended, or a switch made from the
terminal) is caught by [[atlas/ui/components/BuildChangeBanner|BuildChangeBanner]]'s "New Build
Available!" banner on focus/visibility.

## Failure

A rejected `switchTo` returns to `idle` and raises an error toast: "Switch failed — The launcher
could not be asked to switch mode. Nothing changed." There is no success toast; the reload is the
success.

## Exports

| Export | Type | Purpose |
|---|---|---|
| `BuildModeSwitch` | Component | The button and its dialog; also the default export |
| `SWITCH_TIMEOUT_MS` | constant | `300_000` — the deadline the poll loop gives up at |

`entryFromDocument` and `fetchServedEntry` are imported from `frontend/src/utils/buildMode.ts`,
beside `buildModeInfo`, so both are testable without a browser.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `modeService` (`@/services/domains/system/modeService`) | service | `GET` current mode, `POST` the switch |
| `crossTab` (`@/services/crossTab/crossTab`) | service | `publishReload('mode-switch')` — the coordinated reload's announcement |
| `useNotificationStore` | store | The failure toast |
| `PortalTooltip` (`./ui/PortalTooltip`) | component | Names the button: build cost and hot reload trade-off |
| `Modal` (`./ui/Modal`) | component | The house dialog shell the four phases render in |
| `entryFromDocument`, `fetchServedEntry` | functions (`@/utils/buildMode`) | The served-entry comparison, imported — not defined here |

## Related

- [[atlas/ui/components/BuildModeBadge|BuildModeBadge]] — reports the mode this control changes.
- [[atlas/ui/components/BuildChangeBanner|BuildChangeBanner]] — the asleep-tab net's banner.
- `pages/Dashboard.tsx` — the only consumer.
