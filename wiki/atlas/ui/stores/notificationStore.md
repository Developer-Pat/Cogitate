---
title: notificationStore
type: atlas-store
path: frontend/src/stores/notificationStore.ts
confidence: high
verified: 2026-12-05
updated: 2026-12-05
tags: [type/store, domain/atlas-ui]
---
# notificationStore

**Path**: `frontend/src/stores/notificationStore.ts`
**Type**: store (Zustand; no `persist`)

## Purpose

The toast queue — the array `NotificationContainer` renders — and the single choke point every toast passes through. `addNotification` does five things in order: applies the suppression gate, appends the toast, records the message in the [[atlas/ui/stores/messageStore|message center]], broadcasts it to the other tabs, and arms the auto-remove timer. The typed helpers (`addSuccess`/`addError`/`addWarning`/`addInfo`) all funnel into it.

There is **no store-level dedupe**: every call records a toast. Replay suppression is the bus bridge's job (`hooks/useNotifyBridge.ts` checks what has already been recorded); the message center dedupes by `eventId`.

## State Shape

```typescript
export interface Notification {
  source?: string              // 'exa' for bus payloads, 'app' default
  bypassSuppression?: boolean  // show even while notifications are muted
  sticky?: boolean             // stays until dismissed (no auto-remove timer)
  eventId?: string
  id: string
  type: 'success' | 'error' | 'warning' | 'info'
  title: string
  message?: string
  timestamp: number
  duration?: number
  action?: { label: string; href?: string; onClick?: () => void }
}

interface NotificationStore {
  notifications: Notification[]
  soundMutedIds: string[]      // per-toast sound-off, the toast stays
  toggleToastSound: (id: string) => void
  addNotification: (n: Omit<Notification, 'id' | 'timestamp'>) => void
  removeNotification: (id: string) => void
  clearNotifications: () => void
  addSuccess: (title, message?, duration?, action?, source?, eventId?) => void
  addError: (title, message?, duration?, action?, source?, eventId?) => void
  addWarning: (title, message?, duration?, action?, source?, eventId?) => void
  addInfo: (title, message, duration?, action?, source?, eventId?) => void
}
```

## Actions

| Action | Behavior |
|---|---|
| `addNotification(n)` | Creates the id and timestamp, defaults `duration` to 5000 ms. |
| `removeNotification(id)` | Filters the toast out. |
| `clearNotifications()` | Empties the array. |
| `toggleToastSound(id)` | Adds/removes the id in `soundMutedIds`; the container's sticky-sound cycle reads it. |
| `addSuccess` / `addError` / `addWarning` / `addInfo` | Thin wrappers that call `addNotification` with the type set. |

### What `addNotification` does

1. **Suppression gate** — if `useNotificationConfigStore`'s config says `suppressed`, the toast is *not* added, unless the notification carries `bypassSuppression` (the mute-restore announcement). The message center and the cross-tab broadcast still happen: suppression hides the toast, not the record.
2. **Toast append** — `notifications: [...state, newNotification]`.
3. **Message center** — `useMessageStore.addMessage({ eventId, kind: source === 'exa' ? 'exa-notify' : 'app-notify', source, type, title, message })` in a try/catch so a message-store failure cannot break toasts. This is how frontend-local errors (apiClient, components) reach the center — the bus bridge only sees backend events.
4. **Cross-tab** — `crossTab.publishNotify(...)` in a try/catch; other tabs' receivers add to *their* message store without re-broadcasting (no loop).
5. **Auto-remove** — when the toast was shown (`!suppressed`), is not sticky, and has `duration > 0`, a `setTimeout` removes it. Sticky toasts stay until dismissed.

## Selectors / Exports

- `useNotificationStore` — the only export; consumers use inline selectors or `getState()`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `zustand` (`create`) | lib | Store factory |
| `./messageStore` | store | Every toast is also recorded in the message center |
| `./notificationConfigStore` | store | The `suppressed` flag for the toast gate |
| `../services/crossTab/crossTab` | service | `publishNotify` to other tabs |

## Usage Example

```tsx
useNotificationStore.getState().addSuccess('Saved', 'The macro set was updated.')
```

## Data Flow / Notes

- **Not persisted** and no `devtools`: toasts are per-load, per-tab.
- Roughly 67 files in `frontend/src` reference this store; 43 modules call the `add*` helpers directly. `components/NotificationContainer.tsx` is the renderer; `hooks/useNotifyBridge.ts` and `services/crossTab/crossTabNotifyReceiver.ts` are the bus/cross-tab writers.
- The suppression/history rules live in [[dev-notes/message-center|the Message Center notes]].

## Related

- [[atlas/ui/stores/messageStore]] — the record every toast also lands in
- [[atlas/ui/components/NotificationContainer]] — renders the toast list
- [[atlas/ui/pages/NotificationsConfig]] — the notification preferences surface
