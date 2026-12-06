---
title: useNotifications
type: atlas-hook
path: frontend/src/hooks/useNotifications.ts
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---
# useNotifications

**Path**: `frontend/src/hooks/useNotifications.ts`
**Type**: hook

## Purpose
Toast notification helpers — success/error/warning/info, remove, clear. Thin wrapper over notificationStore.

## Exported API
```typescript
export function useNotifications(): {
  notifySuccess, notifyError, notifyWarning, notifyInfo,   // (title, message, duration?)
  removeNotification, clearNotifications,
}
```
`addNotification` is deliberately NOT returned — the typed helpers are the surface.

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| useNotificationStore | stores/notificationStore.ts | Toast state + actions |

## Usage Example
```tsx
const { notifySuccess } = useNotifications()
notifySuccess('Saved!', 'The profile was updated.')
```

## State / Data Flow
- Direct store passthrough; no local state

## Related
- `components/NotificationContainer.tsx` — renders the queued toasts
- `stores/notificationStore.ts` — the store behind it
- Consumers: `pages/RagIndex.tsx`, `components/features/rag/IngestablesTab.tsx`, `hooks/useWorkflowExecution.ts`