---
title: TitleGenerationService
type: atlas-service
path: frontend/src/services/domain/TitleGenerationService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# TitleGenerationService

**Path**: `frontend/src/services/domain/TitleGenerationService.ts`
**Type**: service — an exported class with no singleton; every caller would have to instantiate it

## Purpose

Asks the configured model for a 3–7 word session title. **It has no consumer in the app** — the live title path is
[[atlas/ui/services/domain/TitleService|TitleService]], and this class is a leftover of the extraction that
produced it.

## Exported API

```typescript
class TitleGenerationService {
  generateTitle(assistantMessage: string, model: string): Promise<string>          // throws on failure
  generateTitleWithFallback(assistantMessage: string, model: string): Promise<string>
  generateFallbackTitle(assistantMessage: string): string                          // first 50 chars, trimmed
}
```

## Data Flow / Notes

- **It calls the chat completion API, not a title endpoint.** `chatService.createChatCompletion()` with a 30 s
  timeout, `temperature: 0.3`, `max_tokens: 50`, a fixed system prompt and the model id passed through as
  `provider/model`. There is no `/generate-title` request here — that is `TitleService`'s path.
- **The title is the first choice's content**, trimmed and stripped of one leading and one trailing quote.
- **`generateTitleWithFallback` swallows the failure** and returns the first 50 characters of the assistant
  message, so a caller that wants a title always gets something.
- **No envelope check.** `chatService.createChatCompletion()` returns `ApiResponse`; this class reads
  `response.data?.choices` and throws `No title generated` when the envelope carries an error — a generic message
  that discards the backend's reason.
- **`buildTitlePrompt` interpolates the whole assistant message** into the prompt and asks for the title alone,
  with no length ceiling on the input.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `chatService.createChatCompletion` | `@/services/domains/llm/chatService` | the generation call |
| `frontendLoggingService` | `@/services/frontendLoggingService` | six log lines per attempt |
| `ChatCompletionRequest` | `@/services/domains/llm/chatService` | request type |

## Consumers

None in the app. Its only reference is `services/domain/__tests__/TitleGenerationService.test.ts`, which is why it
survives removal.

## Related

- [[atlas/ui/services/domain/TitleService|TitleService]] — the live title path (`generateTitleInBackground`)
- [[atlas/ui/services/domains/llm/chatService|chatService]] — the transport this class borrows

## Deprecation / Obsolete Notes

**Obsolete — test-only.** Superseded by `TitleService`; no production consumer. Either the test goes and the
module with it, or the class is adopted deliberately — but a class kept alive by its own test is the dead-code
pattern the audit exists to find.
