---
title: BuildChangeBanner
type: atlas-component
path: frontend/src/components/BuildChangeBanner.tsx
confidence: high
updated: 2026-12-15
verified: 2026-12-15
tags: [type/component, domain/atlas-ui]
---

# BuildChangeBanner

**Path**: `frontend/src/components/BuildChangeBanner.tsx`

## Purpose

The **asleep-tab net** for the frontend mode switch (Phase C): a tab that missed the cross-tab
`reload` message — suspended during the switch, or a switch made from the terminal — still learns
that a different build is being served. Mounted **app-wide** in `App.tsx` beside
`NotificationContainer`, so it covers every page; its Reload is a plain `window.location.reload()`,
so the sign-in and the persisted stores survive.

## How it detects a new build

It compares the entry module the server serves with the one this page was loaded from, using the
same pure helpers as the switch's poll (`utils/buildMode.ts`):

1. `entryFromDocument(document)` — the first `script[type="module"][src]` in the loaded page;
2. `fetchServedEntry()` — `GET /` with `cache: 'no-store'`, parsed by `entryFromHtml`;
3. a served entry that is present, different from the loaded one, and not the dismissed one raises
   the banner.

The check runs on mount and again on `visibilitychange` → `visible` and on `window.focus`. A
missing response (server down mid-switch, error page) proves nothing and is ignored.

## The banner

`fixed bottom-4 right-4 z-50` with `style={{ maxWidth: 'var(--content-measure)' }}` (28rem), an
`alert alert-info` with an info glyph, the title **New Build Available!**, the line "A different
build is now being served. Reload to pick it up.", and the button pair:

| Button | Effect |
|---|---|
| **Later** | hides the banner and remembers the dismissed entry, so a focus re-check does not raise it again |
| **Reload** | `window.location.reload()` — a plain reload, NOT `CacheBuster`'s Clear Cache reset |

## State

`newBuildEntry` (the served entry that differs, null when quiet) and a `dismissedEntry` ref.
Renders nothing when there is no new build.

## Props

None — zero-argument component.

## Related

- [[atlas/ui/components/BuildModeSwitch|BuildModeSwitch]] — announces the landed switch over the cross-tab
  channel; this is the net for a tab that missed that message.
- [[atlas/ui/components/CacheBuster|CacheBuster]] — the version-change banner and Clear Cache reset, on the
  Dashboard only.
- `services/crossTab/crossTabReloadReceiver.ts` — the receiver that reloads the awake tabs.
- `utils/buildMode.ts` — `entryFromHtml`, `entryFromDocument`, `fetchServedEntry`.
