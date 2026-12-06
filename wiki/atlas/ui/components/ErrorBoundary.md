---
title: ErrorBoundary
type: atlas-component
path: frontend/src/components/ErrorBoundary.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# ErrorBoundary

**Path**: `frontend/src/components/ErrorBoundary.tsx`

## Purpose

The class-based React error boundary. `getDerivedStateFromError` flips it to the fallback;
`componentDidCatch` logs to `frontendLoggingService` (`ErrorBoundary`, the error and its
`componentStack`), stores the error, then calls `onError` when supplied.

The default fallback is a full-page card: error glyph, "Something went wrong", the line
"We encountered an unexpected error. It has been written to the local log.", a
`mockup-code` block with the error and component stack in DEV only, three actions — **Try Again**
(clears the error state and re-renders the children), **Reload Page** (`window.location.reload()`),
and **Go Home** (a router `Link` to `/`) — and a closing line that points at `/logs` for the record,
since the app has no support channel to name. A `fallback` prop replaces the card entirely, and gets
no access to the error.

## Where it is mounted

`App.tsx` wraps **every routed element** inside its `RouteGuard`, so a throw from a page component
itself cannot unmount the shell. Twenty-four files import it in all — `App.tsx` and 23 others: most
pages wrap their own content, and several debugging panels and feature components wrap their own
regions.

The logging is local: nothing leaves the browser except through `frontendLoggingService`, and the
fallback's line says exactly that.

## Props

```typescript
interface Props {
  children: ReactNode
  fallback?: ReactNode
  onError?: (error: Error, errorInfo: ErrorInfo) => void
}
```

## Exports

`ErrorBoundary` (named) and the default export aliasing it — nothing else.

## State

`{ hasError, error?, errorInfo? }` — the error and info exist so DEV can print them; recovery is the
Try Again reset.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react` (`Component`, `ErrorInfo`, `ReactNode`) | library | The boundary lifecycle |
| `react-router-dom` (`Link`) | library | The "Go Home" action |
| `frontendLoggingService` | service (`../services/frontendLoggingService`) | Error and warning records |

## Related

- `components/__tests__/ErrorBoundary.test.tsx` — the unit tests.
- `App.tsx` — the app-level mount: one per routed element, outside the page.
