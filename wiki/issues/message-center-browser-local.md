---
title: The Message Center is one browser's queue, not the record — a months-old toast queue re-announces, and Clear all is one unconfirmed press
type: issue
category: issues
order: 11
confidence: high
created: 2026-12-19
updated: 2026-12-19
tags: [type/issue, domain/frontend, domain/workflows]
---

# The Message Center is one browser's queue, not the record — a months-old toast queue re-announces, and Clear all is one unconfirmed press

**Status**: **RULED — A** *(2026-12-19)*. Keep the Message Center browser-local and fix the promise:
the copy says "this browser", Clear all confirms, the "record" wording goes, the toast queue expires,
the double poll emits once. Landing: pending.
**Found**: 2026-12-19, from the 2026-12-18 investigation of "someone activated market watch" — nine
messages stamped 20:15:49 from eight products dated 2026-08-18/22. Every line number below was
re-measured 2026-12-19.
**Where**: `frontend/src/stores/messageStore.ts`, `frontend/src/pages/Messages.tsx`,
`frontend/src/hooks/useWorkflowToasts.ts` (+ `useNotifyBridge.ts`, `notificationStore.ts`),
`frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/config/routes.ts`,
`frontend/src/pages/NotificationsConfigPage.tsx`,
`backend/app/workflows/distribution/distributors.py`,
`backend/app/workflows/api/workflow_router.py`, `wiki/help/messages.md`.

---

## The short version

The Message Center (`/messages`) is fed by the zustand `messageStore`, persisted per browser under
`localStorage['cogitate-messages']` (`messageStore.ts:177`) and capped at 500 rows (`:41`). The
backend has **no messages table and no history endpoint**: the only messaging route is
`GET /api/v1/messaging/stream` (SSE) and the notifications router carries `config | test` only; the
one `*messages*` table in the schema is `chat_messages` (a chat session's turns). Cross-tab sync
keeps the tabs of ONE browser in step (`messageStore.ts:191`); another browser, another machine or
cleared site data shows its own list. Yet the store's comments call it **"the RECORD — every firing
lands"** (`messageStore.ts:80`), the page tooltip calls it "the system message queue"
(`Messages.tsx:430`), and the Help page says **"this page is the record you can return to"**
(`wiki/help/messages.md:18`). The durable record already exists server-side — the `logs` table
(46 rows), `workflow_execution_history` (178 rows), the product files and `data/monitor/products.json`
(8 entries). Three behaviours turn the over-claim into damage: **Clear all** empties the whole
center in one unconfirmed press (`Messages.tsx:656` → `messageStore.ts:160`); the **product toast
queue never expires** (`ToastDistributor`, `distributors.py:146`; the read filters `since` only,
`workflow_router.py:1384`), so a browser with no cursor drains months-old products as news; and
React **StrictMode's double mount** runs the poll twice — the first emits the backlog summary and
moves the cursor, the second answers the same backlog with every item: 8 entries → **9 messages**
stamped with receive time.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `frontend/src/stores/messageStore.ts:177` | persist `name: 'cogitate-messages'` — one browser's `localStorage`; cap `MAX_MESSAGES = 500` (`:41`) | every toast in this browser |
| 2 | `messageStore.ts:119` | `timestamp: Date.now()` — RECEIVE time, never the product's `created_at` | product toasts via `useWorkflowToasts` |
| 3 | `messageStore.ts:191` | `storage` listener → `persist.rehydrate()` — cross-tab sync of one browser only | other tabs of this browser |
| 4 | `messageStore.ts:80` (header `:2`) | comment "the center is the RECORD — every firing lands"; header "the system message queue" | — (the over-claim) |
| 5 | `frontend/src/pages/Messages.tsx:656-662` | **Clear all** → `onClick={clearAll}`, no confirmation | the page's controls row |
| 6 | `messageStore.ts:160` | `clearAll` → `messages: []` + 60-min content tombstones (a replayed bus event does not re-add) | the Clear all button |
| 7 | `Messages.tsx:430` · `:64` · `frontend/src/config/routes.ts:181` | copy: "The system message queue — the notifications from the bus and the local errors" | the banner tooltip, page title, route description |
| 8 | `wiki/help/messages.md:15-18` · `:52` | "The Message Center is where the system's messages land … this page is the record you can return to"; "The messages persist across page reloads (stored in your browser)" | the in-app Help (context `messages`) |
| 9 | `frontend/src/pages/NotificationsConfigPage.tsx:123` · `:206` | "Muted … — the message center keeps recording" | the mutes' success toast and tooltip |
| 10 | `backend/app/api/v1/messaging/router.py:46` | the only route: `GET /stream` (SSE) | the frontend feed (`messagingFeed.ts`) |
| 11 | `backend/app/api/v1/notifications_router.py:57,63,98` | `GET /config`, `POST /test`, `PUT /config` — no list, no delete | Setup ↔ notifications |
| 12 | `cogitate.db` tables | no Message Center table: the only `%mess%` table is `chat_messages`; `logs` 46 rows · `workflow_execution_history` 178 rows | the Logs page, the execution records |
| 13 | `backend/app/workflows/distribution/distributors.py:146` | `ToastDistributor` — appends to `data/monitor/toasts.json`, `MAX_ENTRIES = 200` (`:157`), entry carries `created_at` (`:181`); **no age bound on write** | every workflow product delivery |
| 14 | `backend/app/workflows/api/workflow_router.py:1365` | `GET /workflows/toasts?since=` — filters `since` only (`:1384-1385`); **no age bound on read** | `useWorkflowToasts` (15 s poll) |
| 15 | `frontend/src/hooks/useWorkflowToasts.ts:29,31,43` | cursor `workflow_toast_cursor`; `isBacklog = !seenRef.current && toasts.length > 3` (`:43`); summary `:46`, per-item loop `:59-72`; effect `:85-89` | mounted once in `frontend/src/App.tsx:707` |
| 16 | `frontend/src/main.tsx:28` | `<StrictMode>` (dev) — the mount effect fires twice | dev only |
| 17 | `data/monitor/toasts.json` — now `[]` | held 8 unread entries from 2026-08-18/22 (6 `market_alert`, 2 `rss_digest`); drained 2026-12-18; `data/monitor/products.json` keeps the same 8 products | the queue + the products page |

**How the toasts reach the store** — checked at each writer: `notificationStore.addNotification`
writes the toast AND `messageStore.addMessage` (`notificationStore.ts:101-109`); the bus bridge
(`useNotifyBridge.ts`) and the cross-tab receiver (`crossTabNotifyReceiver.ts:33`) call the same
store; the workflow poller goes through `addInfo` (`useWorkflowToasts.ts:46,65`) → `addNotification`.
So every feed converges on one store — and that store is this browser's.

## The issue, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph BROWSER["THIS BROWSER — the Message Center is one browser's queue"]
    direction LR
    BUS["notify:* over SSE"] --> NS["notificationStore"]
    Q["toasts.json → GET /workflows/toasts"] --> POLL["useWorkflowToasts<br/>15 s poll"] --> NS
    ERR["local errors"] --> NS
    NS --> MS["messageStore<br/>localStorage cogitate-messages<br/>500 cap · receive time"] --> PG["/messages"]
  end
  BROWSER ~~~ SERVER
  subgraph SERVER["THE SERVER — the durable record already exists"]
    direction LR
    LOG["logs table<br/>46 rows"] ~~~ EXE["workflow_execution_history<br/>178 rows"] ~~~ PROD["data/monitor/products.json<br/>8 entries"]
  end
  MS -. "the copy calls it the record" .-> CLAIM["cleared data · another browser ·<br/>a new machine loses it"]
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  class CLAIM bad
  class LOG,EXE,PROD good
```

**Fig. 1 — where a notification lands, and where the record actually is.** Blue: the one path a
toast takes, ending in this browser's `localStorage`. Green: the durable homes the app already
keeps. Red: what the override-claim costs — the copy presents the per-browser queue as the record.

## The options

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — keep it browser-local, fix the promise (ruled)"]
    direction LR
    A1["copy: this browser<br/>store comments: the logs are the record"] --> A2["Clear all confirms"] --> A3["the toast queue expires"] --> A4["the double poll emits once"]
  end
  A ~~~ B
  subgraph B["OPTION B — make it durable (not taken)"]
    direction LR
    B1["a messages table +<br/>GET/DELETE /api/v1/messages"] --> B2["every browser sees the same list"] --> B3["a second record beside the logs"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#20242c,stroke:#6b7280,color:#d0d0d0
```

**Fig. 2 — the two shapes, the ruling marked.** Green: the ruling — browser-local, the promise
fixed. Grey: the durable store, not taken.

| | A — browser-local, fix the promise | B — make it durable |
|---|---|---|
| what it adds | copy edits, a Clear all confirm, a queue TTL, a one-poll guard | a messages table + migration, `GET/DELETE /api/v1/messages`, a writer on every delivery, cross-browser sync |
| who sees the list | this browser only | every browser |
| where the record lives | the server's logs, execution history and products — already there | a second copy beside them |
| where it breaks down | a cleared browser loses its list (it is a notification queue, not the record) | two records of the same events to keep in step |
| cost | a session (frontend copy + one confirm + a TTL constant + the poll guard) | a migration, endpoints, a bus writer and tests |

**The ruling: A (2026-12-19).** In the user's words: *"we want browser local, no durable backend
message table since we already have logging for durability."*

## What is already settled (do not re-litigate)

- **The Message Center is this browser's notification queue, not the system's record.** The durable
  record is the `logs` table (the Logs page), `workflow_execution_history`, and the product files +
  `data/monitor/products.json`. Nothing is added to the backend.
- **Cross-tab sync stays** — tabs of one browser are kept in step by the `storage` listener
  (`messageStore.ts:191`); that is not a cross-browser feature.
- **Product toasts carry no expiry today** and the queue is capped at 200 entries (`:157`) — the
  expire half of A bounds their LIFE.
- **The tombstone TTL (60 min) stays** (`messageStore.ts:52`): a cleared/deleted message's content
  is suppressed for an hour so a reload replay does not re-add it; a genuinely new occurrence
  records again.
- **The three feeds share one store** through `notificationStore.addNotification` — do not add a
  second writer.

## Where the work lives

- `frontend/src/stores/messageStore.ts` — the header and "RECORD" comments say this browser's
  notification queue; durable record = the logs.
- `frontend/src/pages/Messages.tsx` — "this browser" copy (page title, banner tooltip, empty
  state); **Clear all** opens a confirm modal (and **Delete N selected** the same); confirm clears.
- `frontend/src/config/routes.ts` — the route description says this browser.
- `frontend/src/pages/NotificationsConfigPage.tsx` — "keeps recording in this browser".
- `wiki/help/messages.md` — the intro and persistence lines say this browser; the record lives on
  the Logs page; Clear all confirms.
- `frontend/src/hooks/useWorkflowToasts.ts` — one poll in flight at a time, and a response whose
  cursor has moved is dropped (the StrictMode double mount emits once).
- `backend/app/workflows/distribution/distributors.py` + `backend/app/workflows/api/workflow_router.py`
  — an entry older than the TTL is dropped on write and on read.
- Tests: `backend/tests/workflows/test_distribution.py`,
  `backend/tests/api/v1/test_workflow_monitor_queue_api.py`,
  `frontend/src/hooks/__tests__/useWorkflowToasts.test.ts` (new),
  `frontend/src/pages/__tests__/Messages.test.tsx` (new).
