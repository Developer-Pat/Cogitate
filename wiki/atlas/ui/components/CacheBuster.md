---
title: CacheBuster
type: atlas-component
path: frontend/src/components/CacheBuster.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---

# CacheBuster

**Path**: `frontend/src/components/CacheBuster.tsx`

## Purpose

A **Clear Cache** button in the Dashboard header, plus the "New Version Available!" banner that
appears when the served build differs from the one this browser last saw.

Version comes from `import.meta.env.VITE_APP_VERSION` (Vite, build time; falls back to `dev`) and is
compared with `localStorage['app_version']` on mount: a stored value that differs from the current
one shows the banner, and the current value is then written back so the prompt appears once per
deployment.

## The two actions

Both the button and the banner's **Update Now** run the same reset:

1. send a `cache_clear` log by `navigator.sendBeacon` to `${origin}/api/v1/logs/frontend` (fire and
   forget — it survives the unload), with the current timestamp, level, source and the
   localStorage / sessionStorage key counts;
2. remove every `localStorage` key except `auth_token` and `user_preferences`;
3. `sessionStorage.clear()`;
4. `window.location.reload()`.

**Later** dismisses the banner and writes the current version to `app_version`, so the prompt does
not return for that build.

## What it renders

- The button: `Tooltip` (position `bottom`, "Clear browser cache and reload") around
  `btn btn-xs btn-primary` with a refresh glyph and the label `Clear Cache`.
- The banner: `fixed bottom-4 right-4 z-50 max-w-sm`, an `alert alert-info` with an info glyph,
  "New Version Available!", "Updated from v{stored} to v{current}", and the Later / Update Now pair.

## State

`currentVersion` (set from the build constant), `storedVersion` (`'none'` when nothing is stored),
`showUpdatePrompt`. The mount effect is keyed on the version and also seeds `app_version`.

## Props

None — zero-argument component.

## Related

- `pages/Dashboard.tsx` — the only consumer; the version span beside it reads the same
  `app_version` key (with the build constant as its first source).
- [[atlas/ui/components/ui/Tooltip|Tooltip]] — presentational wrapper.
