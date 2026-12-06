---
title: MarkdownText
type: atlas-component
path: frontend/src/components/ui/MarkdownText.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---

# MarkdownText

**Path**: `frontend/src/components/ui/MarkdownText.tsx`

## Purpose

Renders markdown on the **small** surfaces — the Exa side panel's messages and the command box's
answer. Exa writes markdown; as a plain `<p>` a link is only characters, a list is dashes and a
table is pipes.

It lives in the shared kit because it is generic: it knows nothing about agents, Exa or chat, and
more than one surface renders markdown.

## Why not ResponseStream

`ResponseStream` is the chat's renderer and carries TTS, the cognitive indicator, mermaid, the fold
and the macro keyboard. The job here is "show what the model wrote and make the links work" inside a
compact panel; reusing the chat component would drag chat behaviour onto a flyout.

## Streaming: why it splits into blocks

Text that **grows** re-parses on every update, and re-parsing a whole document per token is the
expensive shape. So the text is cut at block boundaries by `splitStreamingMarkdown`
(`utils/text/streamingMarkdown.ts`) and each block is a memoized `<MarkdownBlock>` keyed on its
text: while a reply streams only the block still being written re-parses, and finished blocks are
skipped. The splitter is **conservative** — a false split renders wrong, a missed split only costs
time — so it returns the whole text as one block whenever it is unsure.

Measured on the Exa panel: a ~40 s streaming turn went from ~31 s to ~3 s of long-task time.

## The two link rules

| `href` | Rendered as | Why |
|---|---|---|
| starts with `/` | router `Link`, no `target` | a clicked link navigates **in place** |
| anything else | `<a target="_blank" rel="noopener noreferrer">` | a model-written link must never navigate the SPA away from the page, nor reach `window.opener` |

Links carry `link link-primary`. This is deliberately unlike the navigation **command verbs**, which
open a new tab — an AI-driven jump must not destroy the user's session, a user's click is a
different intent.

## Deliberate omissions

- **No `rehype-highlight`** — syntax colouring is a chat-surface luxury; code renders as
  `<pre><code>`.
- **No raw HTML** — react-markdown escapes it, so an answer cannot inject markup.
- `remark-gfm` is enabled, which is what makes tables render.

## Props

```typescript
interface MarkdownTextProps {
  children: string   // the markdown
  className?: string // layout only; the panel keeps its own scroll
}
```

## Used by

- [[atlas/ui/components/features/agentInteraction/AgentPanel|AgentPanel]] — the Exa side panel's message rows.
- `components/features/agentInteraction/CommandBoxPanel.tsx` — the answer text.

## Related

- [[atlas/ui/components/features/agentInteraction/ResponseStream|ResponseStream]] — the chat's
  fuller renderer.
- [[atlas/ui/pages/WikiViewer|WikiViewer]] — the same link rule, independently.
- [[dev-notes/frontend/app-navigation-channels|Navigating the app]] — the three nav channels.
