---
title: Conduit Routing
type: atlas-entity
path: backend/app/services/cognitive_pipeline/conduit.py
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/entity, domain/entities]
---

# Conduit Routing

How each message is processed: the conduit decides the processing
path per message — SHALLOW by default, HYBRID only when the first
pass is genuinely insufficient. **No automatic delegation** — the
user explicitly picks when to hand off (chat_delegate).

## The conduit decision flow

`conduit_route()` (`backend/app/services/cognitive_pipeline/
conduit.py`) is a pure decision — it takes the message, the executor
strategy, the accumulated content, `tools_were_used` and
`answer_truncated`, and returns a `ConduitDecision`.

1. **SHALLOW (default)** — the tool loop's result IS the answer (the
   streaming tool loop runs until the model writes its final text;
   no second pass). This is the route for the vast majority of
   turns, including tool-using turns.
2. **HYBRID** — only when the agent's cognitive profile has
   `executor=hybrid` AND either the query matches a deep keyword
   (research, analyze, explain, compare, contrast, why, how,
   difference, pros and cons, evaluate, summarize, investigate,
   deep dive, literature review, synthesize) or the first pass was
   cut at the output budget (`answer_truncated`). The deep pass
   then REPLACES the first-pass content (canonical executor
   semantics — it is prompted as "the previous answer was
   insufficient — provide a thorough response").
3. **DELEGATE** — a route value the enum carries and
   `conduit_route()` never returns: delegation is explicit, and the
   target table plus its keyword lists are preserved for a future
   team chat.

## Two triggers that are deliberately absent

- **`tools_were_used` does not force HYBRID** — in the streaming
  router the tool loop already writes the final answer, so a second
  pass duplicates the whole report (the DOUBLE-glitch,
  [[dev-notes/known-issues|Known Issues]]).
- **Answer length is not a trigger** — a short answer that answers
  is a complete answer. What earns a second call is intent (the
  user asked for depth) or a measured shortfall (the provider cut
  the answer at the output budget).

## Relationship to chat_delegate

- `chat_delegate` (chat router) = the explicit handoff endpoint
  (agent-to-agent message, READ-ONLY).
- The conduit is the *policy* layer: SHALLOW default, HYBRID only
  on genuine insufficiency, delegation only when the user invokes
  it.
