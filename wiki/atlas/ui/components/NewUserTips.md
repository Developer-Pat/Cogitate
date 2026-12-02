---
title: NewUserTips (REMOVED)
type: atlas-component
path: frontend/src/components/NewUserTips.tsx (DELETED 2026-08-02)
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---

# NewUserTips (REMOVED)

**Path**: `frontend/src/components/NewUserTips.tsx` — **DELETED 2026-08-02**
**Type**: component (onboarding tips — removed)

## Purpose

Former onboarding-tips component: it fired toaster notifications on the first visit to each route,
gated by the `showNewUserTips` setting (default false). It was already `@deprecated` — the tips
predated the help system.

## What happened

- **Removed 2026-08-02** (user decision: the tips were annoying; the removal had been scheduled).
- The component file was deleted and its mount removed from `App.tsx`.
- `showNewUserTips` went from `types/settings.ts` (field, zod schema, default), `stores/settingsStore.ts`
  (both defaults) and the Settings page's onboarding toggle.
- No tests referenced it.
- It was the last remaining reference to the legacy assistant name in `frontend/src`, so its removal
  completed that zero-reference cleanup.

## Verified at the walk (2026-12-02)

The source file does not exist, `showNewUserTips` appears nowhere in `frontend/src`, and
`wiki/help/` is the surface that replaced the tips.

## Related

- `stores/settingsStore.ts` · `types/settings.ts` — the setting these files no longer carry.
- `wiki/help/` — the help system that superseded the tips.
