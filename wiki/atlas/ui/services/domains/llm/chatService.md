---
title: chatService (llm)
type: atlas-service
path: frontend/src/services/domains/llm/chatService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# chatService (llm)

**Path**: `frontend/src/services/domains/llm/chatService.ts`
**Type**: service — `class ChatService implements IChatService`, exported as the singleton `chatService` (also the file's default export)
**Last Updated**: 2026-12-06

## Purpose

The chat backend client: one non-streaming completion, one streaming completion that hands back the raw `Response`
for an SSE reader, and three health reads. It is the only place the frontend opens the chat stream.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `createChatCompletion(request, { timeout? })` | `POST /api/v1/chat/completions` | `ApiResponse<ChatCompletionResponse>` |
| `createStreamingChatCompletion(request, { signal? })` | `POST /api/v1/chat/stream` (via `apiClient.stream`) | raw `Response` — the caller reads the SSE body |
| `getChatHealth()` | `GET /api/v1/chat/health` | `ApiResponse<ChatHealthResponse>` |
| `getDetailedChatHealth()` | `GET /api/v1/chat/health/detailed` | `ApiResponse<DetailedChatHealthResponse>` |
| `checkChatConnectivity()` | same as `getChatHealth()` | alias |

**Both health routes are absent from the backend.** The chat router serves `/stream`, `/delegate`, `/completions`
and `/sessions/{session_id}` — there is no `/health` or `/health/detailed`, so those two calls fail at the HTTP
layer. Nothing in the app calls them; `checkChatConnectivity` is the alias for the first.

## Streaming — what it sends

`createStreamingChatCompletion` does not post the message list. It takes the **last user message** and posts the
backend's own shape:

```typescript
{
  agent_id: parseInt(request.profile || '1'),
  message: <last user message content>,
  session_id: request.session_id || null,
  stream: true,
  attachment_ids: request.attachment_ids || null,
}
```

So the conversation history is the backend's business (it owns the session), and `profile` carries the agent id as
a string. A caller that expects the full `messages` array to travel on the wire is wrong about this client.

`ChatCompletionRequest` also carries `model`, `generate_title` and an `options` block (temperature / max_tokens /
top_p) — those fields are not sent by the streaming path above.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | `post` for completions, `stream` for SSE |
| `frontendLoggingService` | `@/services/frontendLoggingService` | debug/error lines around both calls |
| `ApiResponse` | `@/types` | return envelope |

## Usage Example

```tsx
const res = await chatService.createStreamingChatCompletion({ messages, profile: String(agentId), session_id })
```

## Data Flow / Notes

- `createStreamingChatCompletion` logs the outgoing backend request and the current message through
  `frontendLoggingService.debug` before opening the stream, then rethrows on failure after logging the error.
- `createChatCompletion` passes `{ timeout }` through to `apiClient` and rethrows.
- Supports cancellation through the `signal` option — `apiClient.stream` forwards it to `fetch`.

## Related

- `frontend/src/services/domain/StreamingService.ts` — the primary consumer (`createStreamingChatCompletion`)
- `frontend/src/services/domain/TitleGenerationService.ts` — consumer of `createChatCompletion`
- `frontend/src/services/index.ts` — barrel export + `ServiceFactory.getChatService()`
- [[atlas/ui/services/domains/llm/agentService|agentService (llm)]] — the agent id the stream's `profile` names

## Deprecation / Obsolete Notes

Active — the core chat path. No deprecation markers. The health pair is dead surface, not deprecated code: the
methods exist, the endpoints do not.
