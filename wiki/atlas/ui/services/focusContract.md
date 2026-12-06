---
title: focusContract
type: atlas-service
path: frontend/src/services/focusContract.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# focusContract

**Path**: `frontend/src/services/focusContract.ts`
**Type**: service — module functions over DOM and `localStorage`; no state, no class

## Purpose

Two questions, answered in one place instead of by every claimant: **does this page own the caret?** and **did
the reader ask to come here?** A page built around one field declares it by putting `data-autofocus` on that
element; anything about to take the caret asks here first.

The handoff half covers the case the declaration cannot: after navigating from the nav box, the caret used to
stay in the box — in the sidebar — because no rule moved it. A navigation the reader **asked for** now leaves a
one-shot token, and the arriving document claims it.

## Exported API

```typescript
FOCUS_HANDOFF_KEY: string                     // 'cogitate-focus-handoff' — the cross-document contract

declaredPrimaryInput(): HTMLElement | null    // the page's `[data-autofocus]`, or null
claimDeclaredPrimaryInput(): void             // the page's own half: focus its declared field
requestPageFocus(): void                      // written BEFORE the navigation
pageFocusRequested(): boolean                 // a PEEK — does not consume
claimPageFocus(): boolean                     // the arrival's half: consume + move the caret
```

## Data Flow / Notes

- **`data-autofocus` is a YIELD, not a gift.** It tells claimants to stand down. It cannot put the caret anywhere,
  so a declaring page also calls `claimDeclaredPrimaryInput()` once on mount — children run before parents in the
  same commit, so the page claims first and the shell's arrival then sees the caret already on the page and
  leaves it alone.
- **The token is `localStorage`, single-use, 10 s.** Half of these arrivals are a **new tab** — a fresh document
  the opener cannot reach — so the request must survive the frame boundary. A request older than 10 s is deleted
  and not honoured.
- **A cold arrival is not a request.** Typed URL, bookmark, reload: no token, so nothing moves the caret and the
  existing rule ("I have to click it before I can type") stands.
- **The fallback target is `<main>`**, focused programmatically (it carries `tabindex="-1"`), when the page
  declares no field.
- **`claimPageFocus()` yields twice**: no fresh request (returns `false`), or the focused element is already inside
  `<main>` and is not `body` (returns `true` without touching the caret — stealing it back would fight this very
  contract).
- **It returns whether the caret actually moved** (`document.activeElement === target`), so a caller can tell a
  refusal from a success.
- **A blocked store costs one caret position, never the navigation** — every storage call is wrapped.

## Dependencies

Browser `document`, `localStorage`. No imports at all — any surface can consult it without a dependency edge.

## Consumers

Six: `App.tsx` (the shell's arrival claim), `components/features/agentInteraction/NavSearchSection.tsx` and
`useCommandBox.ts` (the box that yields and writes the token), and the three pages that declare a primary field —
`pages/Messages.tsx`, `pages/AgentTemplates.tsx`, `pages/WorkflowKinds.tsx`.

## Usage Example

```tsx
// the page: declare the field and take the caret
<input data-autofocus … />
useEffect(() => { claimDeclaredPrimaryInput() }, [])

// the navigator: say the reader asked, before navigating
requestPageFocus()
openTarget(target)
```

## Related

- [[dev-notes/frontend/keyboard-and-focus]] — the current-state dev reference for focus and the hotkey surface
- [[atlas/ui/services/appNavigation|appNavigation]] — the navigator that writes the request
- [[atlas/ui/services/navHistory|navHistory]] — the box's other persistence, same store, different rule

## Deprecation / Obsolete Notes

Active. There is deliberately no app-wide focus or tab-order pass behind this — the contract covers only the
page's declared primary input and the ask-to-arrive handoff.
