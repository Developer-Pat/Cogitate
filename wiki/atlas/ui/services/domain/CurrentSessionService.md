---
title: CurrentSessionService
type: atlas-service
path: frontend/src/services/domain/CurrentSessionService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# CurrentSessionService

**Path**: `frontend/src/services/domain/CurrentSessionService.ts`
**Type**: service — `class CurrentSessionService` behind the singleton `currentSessionService`; in-memory only

## Purpose

The active session and agent, held outside React so a **service** can read the conversation context without
touching a Zustand store or a hook. Setters publish; subscribers get the whole context on every change and once
immediately on subscribe.

No request is made and nothing is persisted: this is a hand-off point between `useAgentInteraction` (which writes
it) and services that need context at call time (`TitleService` reads it).

## Exported API

```typescript
interface SessionContext {
  currentSession: ConversationSession | null
  currentAgent: Agent | null
}

class CurrentSessionService {
  getCurrentSession(): ConversationSession | null
  getCurrentAgent(): Agent | null
  getFirstMessage(): string | null            // messages[0].content, the title path's input
  getLastAssistantMessage(): ConversationMessage | null   // last message whose role is 'assistant'
  getMessages(): ConversationMessage[]
  getMessageCount(): number
  setCurrentSession(session | null): void
  setCurrentAgent(agent | null): void
  setContext(session, agent): void            // one notification for both
  subscribe(cb: (ctx: SessionContext) => void): () => void
  clearContext(): void
  getStatus(): { hasSession, hasAgent, sessionId, agentId, subscriberCount }
  destroy(): void                             // drops subscribers and context
}
```

## Data Flow / Notes

- **`subscribe()` fires the callback immediately** with the current context and then on every change — a
  subscriber never has to seed itself.
- **`setContext()` notifies once**; two separate setters notify twice. That is the only reason it exists.
- **The stored session is the caller's object, by reference** — this service copies nothing, so mutating a session
  object in place updates what every reader sees without a notification.
- **`getLastAssistantMessage()` scans backwards for `role === 'assistant'`**; a session with only a user message
  returns `null` rather than the user's text.
- **`getStatus()` is diagnostics**, and it is the only place that reports `subscriberCount`.
- **`destroy()` clears subscribers and context**; nothing in the app calls it.
- **Tracing is commented out, not wired.** Every setter and `clearContext` carries a commented `traceService.trace`
  block, so the module's history of tracing lives only as dead comments — there is no trace on context changes
  today.

## Dependencies

`@/types/agentInteraction` only (`ConversationSession`, `Agent`, `ConversationMessage`). No services, no stores.

## Consumers

Two: `hooks/useAgentInteraction.ts` (writes both halves with `setContext` on every selection change) and
`services/domain/TitleService.ts` (reads `getCurrentSession()` for the title path).

## Usage Example

```ts
currentSessionService.setContext(session, agent)
const msg = currentSessionService.getLastAssistantMessage()

const off = currentSessionService.subscribe(({ currentSession }) => { /* runs now, then on change */ })
```

## Related

- [[atlas/ui/services/domain/TitleService|TitleService]] — the reader that depends on this context
- [[atlas/ui/services/domain/StreamingService|StreamingService]] — the writer of the messages this service hands out

## Deprecation / Obsolete Notes

Active — two consumers. The commented-out trace calls are the only obsolete part.
