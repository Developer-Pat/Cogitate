---
title: MessagePreviewCard
type: atlas-component
path: frontend/src/components/dashboard/MessagePreviewCard.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---

# MessagePreviewCard

**Path**: `frontend/src/components/dashboard/MessagePreviewCard.tsx`

## Purpose

The Dashboard's Message Center card: the five most recent system messages, the unread count, and the
door to `/messages`. It reads the message store directly — no fetch of its own — so it reflects what
the notifier has already delivered to this browser.

No props.

## What it renders

- **Header** — "Messages", plus a `badge badge-error badge-outline badge-sm` reading "N unread" only
  while `unreadCount > 0`, and a "View all" button (`btn btn-outline btn-xs`) that navigates to
  `/messages`.
- **Rows** — `messages.slice(0, 5)`: a 2×2 type dot (`bg-info` / `bg-success` / `bg-warning` /
  `bg-error`, falling back to `bg-base-content/30` for an unknown type), the title truncated to one
  line, and a time rendered `toLocaleString` with hour/minute in the browser's locale.
- **Read state** — a read row renders at `opacity-60`; it is not hidden.
- **Empty state** — "No messages yet — the system notifications land here."

## Store reads

| Selector | Purpose |
|---|---|
| `useMessageStore(s => s.messages)` | The list the first five are sliced from |
| `selectUnreadCount` | The unread badge; the store's derived count, not a recount here |

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `useMessageStore`, `selectUnreadCount` | store (`@/stores/messageStore`) | Messages and the unread total |
| `useNavigate` | react-router-dom | "View all" |

## Consumers

- [[atlas/ui/pages/Dashboard|Dashboard]] — rendered in the page's lower grid.

## Related

- [[atlas/ui/pages/Messages|Messages]] — the full Message Center, and the store's other surface.
- [[atlas/ui/components/dashboard/Dashboard Index|Components — dashboard]] — the area index.
