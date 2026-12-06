---
title: sseClient
type: atlas-service
path: frontend/src/services/sseClient.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# sseClient

**Path**: `frontend/src/services/sseClient.ts`
**Type**: service — `class SSEClient` (also the default export) plus the static-only `SSEClientFactory`

## Purpose

A thin `EventSource` wrapper: open a connection, parse JSON payloads, and retry on error. The factory in the
same file pre-configures the app's four streams. Note what it does **not** carry — no auth header, no
credentials beyond a `withCredentials` flag, no heartbeat: `EventSource` cannot send headers, so a stream that
needs a token cannot use this wrapper.

## Exported API

```typescript
interface SSEEvent { id?: string; event?: string; data: string; retry?: number }

interface SSEOptions {
  url: string
  headers?: Record<string, string>   // DECLARED BUT UNUSED — EventSource sends no custom headers
  withCredentials?: boolean
  retryInterval?: number              // default 3000
  maxRetries?: number                 // default 5 — see the dead branch below
  onOpen?: (event: Event) => void
  onMessage?: (event: SSEEvent) => void
  onError?: (event: Event) => void
  onClose?: (event: Event) => void
}

class SSEClient {
  constructor(options: SSEOptions)
  connect(): void
  disconnect(): void
  getConnectionStatus(): 'connected' | 'connecting' | 'disconnected' | 'error'
  addEventListener(eventType, listener): void
  removeEventListener(eventType, listener): void
}
```

| Factory method | URL | retryInterval / maxRetries |
|---|---|---|
| `createLLMStreamClient(sessionId, onMessage)` | `/api/v1/chat/stream?session_id=<id>` | 2000 / 3 |
| `createWorkflowProgressClient(workflowId, onMessage)` | `/api/v1/workflows/<id>/progress` | 3000 / 5 |
| `createSystemMetricsClient(onMessage)` | `/api/v1/system/metrics` | 5000 / 10 |
| `createLogStreamClient(onMessage)` | `/api/v1/system/logs/stream` | 3000 / 5 |

Every URL is `${API_BASE_URL}` + the path.

## Data Flow / Notes

- **Messages.** `onmessage` builds `{ data }` and replaces `data` with the parsed JSON when it parses; a
  non-JSON payload stays a string. No `id`, `event` or server `retry` is read off the message, so a named
  event never reaches `onMessage` — a caller that wants one must use `addEventListener`.
- **Retries are fixed-interval, not backoff.** Each attempt waits the client's own `retryInterval`.
- **A closed readyState is treated as permanent.** On error, if `eventSource.readyState === CLOSED` the client
  logs "workflow likely completed", disconnects and fires `onClose`. This branch keys on the ready state, not
  on an HTTP status, so a completed workflow and an unreachable endpoint are indistinguishable here.
- **`maxRetries` is unreachable.** The counter is zeroed in both `connect()` and `disconnect()`, and every
  retry re-enters `connect()` (which calls `disconnect()` first when a source is still held). The "failed
  after maximum retries" branch therefore never runs: a stream that keeps erroring in the CONNECTING state
  retries at the fixed interval indefinitely.
- **`connect()` sets `isConnected = true` before the socket opens**, so `getConnectionStatus()` reports
  `connected` only when `isConnected` AND `readyState === OPEN` — the flag alone is not the answer.
- **`disconnect()`** clears the pending reconnect timer, closes the source and resets the counter; it is the
  only way to stop a retry loop.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `frontendLoggingService` | `@/services/frontendLoggingService` | every connect / error / retry log line |
| `API_BASE_URL` | `@/services/apiClient` | the base for all four factory URLs |
| `EventSource` | browser API | transport |

## Consumers

Two modules: `hooks/useSSE.ts` (the only real consumer — it wraps every factory in
`useLLMStream` / `useWorkflowProgress` / `useSystemMetrics` / `useLogStream` and also builds a raw `SSEClient`)
and `components/features/workflowExecution/ProgressTracker.tsx`, which imports the `SSEEvent` **type** only.

## Usage Example

```tsx
const client = SSEClientFactory.createLLMStreamClient(sessionId, onMsg)
client.connect()
// …
client.disconnect()
```

## Related

- `frontend/src/hooks/useSSE.ts` — the React wrapper, and the only module that instantiates this class
- [[atlas/ui/services/apiClient|apiClient]] — the other transport: `apiClient.stream()` is a POST + `fetch`
  reader, used where a stream needs a body or an auth header. The chat stream is that one
  (`services/domains/llm/chatService.ts`), not this wrapper.

## Deprecation / Obsolete Notes

Active, but narrow: one consumer, no auth header support, and one dead option (`headers`) plus one dead retry
branch. `apiClient.stream()` is the transport for chat; this wrapper serves progress, metrics and logs.
