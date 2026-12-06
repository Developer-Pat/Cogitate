---
title: Messages
type: atlas-page
path: frontend/src/pages/Messages.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---
# Messages

**Component**: `frontend/src/pages/Messages.tsx`
**Route**: `/messages` (`frontend/src/config/routes.ts`, title "Message Center", `requiresAuth: true`, icon `bell`); sidebar **System**
**Last Updated**: 2026-12-01

## Purpose

The Message Center — the system message queue rendered as a table. The bus's `notify:*` payloads land in `messageStore` (via the bridge); this page views, filters and manages them. The Exa chat surface is a separate page (`/exa`).

## Key Features

- **The table** — checkbox, Title, Type, Time, Source, Read. Title/Type/Time/Source/Read headers sort; the active sort shows an arrow. Unread rows are dimmed, and the Read column holds a **View** badge that opens the full message.
- **The filter row** — the search (title/message), type filter (info / success / warning / error), source filter (the distinct sources), a time-range filter (all / 5m / 20m / 1h / 6h / 24h), and a read-state filter.
- **The counts** — an `N unread` error badge and an `M messages` outline badge beside the filter row.
- **The bulk operations** — select-all over the visible rows, per-row checkboxes, "Delete N selected", "Mark all read" (disabled at zero unread), and "Clear all".
- **The Messaging Test Center** — a collapsed expander, closed by default. **Full Test** runs the six-step center test and shows live step chips plus a PASSED/FAILED verdict; **Single message** sends one message of the chosen type. The panel also reports a delivery echo (delivered / undelivered — the SSE stream is down) and warns when the tab was hidden while sending.
- **The view modal** — the house [[atlas/ui/components/ui/Modal|Modal]] shell at `--dialog-width-lg`: the record id (`msg-…`) and the bus event id (`event: eN`) in mono, type, source, time and the full text; Copy writes the ids, title, type/source/time and the message body to the clipboard.
- **The header** — `PageBanner` (with `hideCommand`) and a button group holding the Exa pill (`ExaPromptFlyout`) and Help (context `messages`). The pill is page-seated so its leftward-opening panel does not run under the nav panel.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| PageContainer | `frontend/src/components/ui/PageContainer.tsx` | Layout wrapper |
| PageBanner | `frontend/src/components/ui/PageBanner.tsx` | Title + tooltip; `hideCommand` |
| ExaPromptFlyout | `frontend/src/components/features/agentInteraction/ExaPromptFlyout.tsx` | The ask-Exa widget |
| Modal | `frontend/src/components/ui/Modal.tsx` | The house shell behind the view modal |
| HelpButton | `frontend/src/components/help/HelpButton.tsx` | Help drawer, context `messages` |

## Hooks / Stores

| Store | Path | Role |
|---|---|---|
| useMessageStore | `frontend/src/stores/messageStore.ts` | The persisted queue: messages, unread count, mark-all-read, clear |
| useNotificationStore | `frontend/src/stores/notificationStore.ts` | Toasts for test sends, copies, bulk actions |
| usePageTitle | `frontend/src/hooks/usePageTitle.tsx` | Document title "Message Center" |

The bus → store bridge is `frontend/src/hooks/useNotifyBridge.ts`; the queue is fed by `notify:*` events.

## Data Flow

- **Read** — the queue comes from `messageStore`, no request of its own. The bridge subscribes to the bus and appends; the store persists.
- **Derived** — search, type, source, time-range and read-state filters run in `useMemo`; sorting is local state over the filtered array.
- **Bulk** — Delete selected, Mark all read and Clear all call store actions; the test actions write synthetic messages through the same path so the full chain (store → toast → badge) is exercised.
- **Full Test** — sends one message per type and waits for each to arrive; steps are recorded as chips and the verdict is the pass/fail of every arrival.

## State

Store: `messages`, `selectUnreadCount`, `markAllRead`, `clearAll`. Local: `search`, `typeFilter`, `sourceFilter`, `timeFilter`, `readFilter`, `sortBy`/`sortDir`, `selected` (a Set of ids), `viewing`, `copied`, the test-send state and the center-test run.

## The entry points

- The **dashboard card** (`MessagePreviewCard`) — the recent five, the unread count, "View all".
- The **chat top-row bell** — the count badge and its tooltip.
- The **sidebar** — System → Messages.

## Related

- The persisted queue: `frontend/src/stores/messageStore.ts`.
- The bus → store bridge: `frontend/src/hooks/useNotifyBridge.ts`.
