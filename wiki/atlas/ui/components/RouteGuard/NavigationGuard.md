---
title: NavigationGuard
type: atlas-component
path: frontend/src/components/RouteGuard/NavigationGuard.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# NavigationGuard

**Path**: `frontend/src/components/RouteGuard/NavigationGuard.tsx`

## Purpose

While `when` is true, it holds a person on the current page across the two exits the browser tells
the page about:

- **`beforeunload`** — sets `preventDefault()` and `returnValue` to `message`, which triggers the
  browser's own "leave site?" prompt.
- **`popstate`** — the back/forward buttons. It shows `window.confirm(message)`; accepting lets the
  navigation stand, cancelling pushes the current URL back (`history.pushState`) so the entry the
  person just left is restored.

Renders `children` unchanged — it is an effect, not a wrapper element.

**What it does not cover:** in-app navigation through react-router (`<Link>` clicks, `navigate()`)
fires neither event, and the component uses no `useBlocker`, so client-side route changes pass
through unguarded.

## Mounted by no route

Only `components/RouteGuard/__tests__/NavigationGuard.test.tsx` renders it; no page mounts it.

## Props

```typescript
interface NavigationGuardProps {
  children: React.ReactNode
  when?: boolean     // default false — listeners exist only while true
  message?: string   // default 'You have unsaved changes. Are you sure you want to leave?'
}
```

## Behaviour details

- Both listeners are attached in one effect keyed on `[when, message]`: flipping `when` to false
  removes them, and a new `message` re-registers them with the new copy.
- The `popstate` handler re-checks `when` before prompting, so a stale handler cannot prompt on its
  own.
- `children` render on every pass; the guard adds no DOM.

## Related

- [[atlas/ui/components/RouteGuard/RouteGuard|RouteGuard]] — the route-permission gate in the same
  directory.
