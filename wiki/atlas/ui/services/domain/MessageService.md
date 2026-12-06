---
title: MessageService
type: atlas-service
path: frontend/src/services/domain/MessageService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# MessageService

**Path**: `frontend/src/services/domain/MessageService.ts`
**Type**: service — `class MessageService`, instantiated once by `StreamingService`; no singleton export

## Purpose

The conversation's message algebra: immutable add / update / remove on a session, the two message constructors a
send uses, the streamed reply's finalization, and three export formats. It holds the session object it is given
and returns a **new** one — nothing here mutates in place.

## Exported API

```typescript
class MessageService {
  // pure session transforms — synchronous, return a NEW session
  addMessageToSession(session, message): ConversationSession
  updateMessageInSession(session, messageId, content, metadata?): ConversationSession | null
  removeMessageFromSession(session, messageId): ConversationSession | null

  // constructs
  createUserMessage(content, agentId): ConversationMessage           // id `msg-<ts>-user`
  createAssistantMessage(agentId, isStreaming = true): ConversationMessage   // id `msg-<ts>-assistant`
  finalizeStreamingMessage(message, content, durationMs, model?, provider?, truncated?): ConversationMessage

  // the only async one
  async deleteMessage(sessionId, messageId): Promise<void>

  formatMessagesForLLM(messages, limit = 20): Array<{ role; content }>
  exportConversation(session, format: 'json' | 'markdown' | 'text' = 'json'): string
}
```

## Data Flow / Notes

- **The three session transforms are pure and synchronous.** They return a new `ConversationSession` with
  `updatedAt` refreshed; `update` and `remove` return **`null`** when the message id is absent (and log a warning),
  so a caller that ignores the null keeps the old session silently.
- **`deleteMessage` always rejects, and that is the contract.** It delegates to
  `sessionSyncService.deleteMessage()`, which refuses because the backend has no message-delete route; the wrapper
  rethrows it as `Failed to delete message: …`. It also does not touch local state — the caller owns the session
  object. Before the fix it logged "Message deleted successfully" over a call that resolved without deleting
  anything (see [[atlas/ui/services/sessionSyncService|Session Sync Service]]).
- **Message ids are `msg-<Date.now()>-<role>`** — two messages of the same role created inside one millisecond
  would collide.
- **`finalizeStreamingMessage` computes the metrics** through `MetricsService.calculateStreamMetrics()` and attaches
  them as `metadata`; `truncated` is added only when true.
- **`formatMessagesForLLM` drops streaming placeholders and takes the LAST `limit` messages** (default 20), mapping
  each to `{ role, content }` — it is the history a send carries.
- **`exportConversation` is client-side only** and has three shapes: JSON (ids, timestamps, metadata),
  markdown (title, agent, created/updated, a section per message with a token/time footer), and text (a plain
  transcript).

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `sessionSyncService` | `@/services/sessionSyncService` | `deleteMessage` — the refusal above |
| `MetricsService` | `@/services/domain/MetricsService` | the stream metrics finalization attaches |
| `frontendLoggingService` | `@/services/frontendLoggingService` | a debug/warning line per transform |
| `ConversationMessage`, `ConversationSession` | `@/types/agentInteraction` | the shapes |

## Consumers

Exactly one: `services/domain/StreamingService.ts`, which instantiates it (`new MessageService()`) and calls it
throughout the streaming path. `MessageBubble.tsx` mentions it in a comment only.

## Usage Example

```ts
const next = messageService.addMessageToSession(session, userMessage)
const done = messageService.finalizeStreamingMessage(placeholder, text, elapsedMs, model, provider)
```

## Related

- [[atlas/ui/services/domain/StreamingService|StreamingService]] — the only holder of an instance
- [[atlas/ui/services/domain/MetricsService|MetricsService]] — the numbers `finalizeStreamingMessage` attaches
- [[atlas/ui/services/sessionSyncService|Session Sync Service]] — the transport behind `deleteMessage`

## Deprecation / Obsolete Notes

Active. `deleteMessage` cannot succeed while the backend has no route: it refuses, which is what the callers above
 it needed to hear.
