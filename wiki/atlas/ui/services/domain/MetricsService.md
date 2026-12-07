---
title: MetricsService
type: atlas-service
path: frontend/src/services/domain/MetricsService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# MetricsService

**Path**: `frontend/src/services/domain/MetricsService.ts`
**Type**: service — a plain class, instantiated by its two consumers (no singleton)

## Purpose

Streaming metrics, computed client-side: tokens per second from a character count, the metadata block
a finished message carries, and the strings a readout renders. Pure — no requests, no state.

## Exported API

| Method | Returns |
|---|---|
| `calculateTokensPerSecond(tokenCount?, totalTimeMs?)` | `number \| undefined` — one decimal, `undefined` when either input is missing or the duration is zero |
| `calculateStreamMetrics(content, durationMs, model?, provider?)` | `MessageMetadata` — `tokenCount` (content length ÷ 4, rounded), `totalTimeMs`, `tokensPerSecond`, `model`, `provider` |
| `formatMetrics(metadata)` | `FormattedMetrics` — `totalTime`, `tokenCount`, `tokensPerSecond`, `model`, `provider` |
| `private formatTime(ms?)` | `string` — `""` when absent, `"500ms"` under a second, `"2.50s"` above |

`FormattedMetrics` is exported beside the class; `MessageMetadata` comes from
`types/agentInteraction`.

## Data Flow / Notes

- **The token count is an estimate, not a tokenizer**: `Math.round(content.length / 4)`. Every metric
  derived from it (t/s included) inherits the approximation.
- **`formatMetrics` renders zero as absent.** `tokenCount` and `tokensPerSecond` are tested for
  truthiness, so a genuine `0` produces an empty string rather than "0 tokens".
- No instance state: two consumers each hold their own `new MetricsService()`, which is harmless.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `MessageMetadata` | `@/types/agentInteraction` | the shape `calculateStreamMetrics` returns |

## Consumers

Two files (measured across `frontend/src`, `__tests__` excluded):

- `services/domain/StreamingService.ts` — `calculateStreamMetrics` when a stream completes.
- `services/domain/MessageService.ts` — `calculateStreamMetrics` when a message is assembled.

## Usage Example

```ts
const metadata = new MetricsService().calculateStreamMetrics('Hello World', 1000, 'gpt-4', 'openai')
const display = new MetricsService().formatMetrics(metadata)   // { totalTime: '1.00s', … }
```

## Related

- [[atlas/ui/services/domain/StreamingService|StreamingService]] — the stream that produces the
  duration
- [[atlas/ui/services/domain/MessageService|MessageService]] — the assembled message the metrics ride

## Deprecation / Obsolete Notes

Active — two consumers, no deprecation markers, no state to drift.
