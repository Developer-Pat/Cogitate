---
title: TopicFlyoutButton
type: atlas-component
path: frontend/src/components/features/agentInteraction/TopicFlyoutButton.tsx
confidence: high
updated: 2026-12-22
verified: 2026-12-22
tags: [type/component, domain/atlas-ui]
---

# TopicFlyoutButton

**Path**: `frontend/src/components/features/agentInteraction/TopicFlyoutButton.tsx`
**Last Updated**: 2026-12-22

## Purpose

A bank-aware meta-topic selector: the trigger opens a flyout listing every system meta-topic. **bank='f'** (default) selects the topic driving the macro keyboard's F/M keys (`selectMetaTopic`); **bank='a'** selects the ACTION-KEY source (`setAKeysDefault` — select IS persist, no separate default step). The store's ACTIVE SURFACE (agent vs exa) scopes the persisted localStorage key either way.

Picking a topic = making it active **and** persisted; there is no separate star/default control in this UI (the store's stored default remains only as the no-selection fallback). The keyboard-attached selectors are **icon-only** with upward-opening flyouts (the chat input sits at the bottom of the page). Loading and empty states are explicit. There is no refresh button — `useMacroSync` reloads from the backend's publishes.

## Props Interface

```typescript
interface TopicFlyoutButtonProps {
  className?: string;
  size?: 'sm' | 'md';
  label?: string;
  dropdownUp?: boolean;
  namespace?: string;
  bank?: 'f' | 'a';
  iconOnly?: boolean;
  dbOnly?: boolean;
}
```

All props are optional:

- `className` (default `''`) — extra classes appended to the wrapper `div`.
- `size` (default `'md'`) — `'sm'` or `'md'` button sizing.
- `label` (default `'Topic'`) — the pill's text (the non-icon form).
- `dropdownUp` (default `false`) — the flyout opens above the trigger (the chat input's four selectors all pass `true`).
- `namespace` — declared in the interface, **not destructured** (vestigial: the topic list is not scoped by it).
- `bank` (default `'f'`) — `'f'` = the F/M topic (`selectMetaTopic`);
  `'a'` = the ACTION-KEY source (`setAKeysDefault`, select = persist).
- `iconOnly` (default `false`) — the keyboard-attached tiny glyph form
  (no label text); the tooltip + aria-label carry the state readout
  ("F topic: X" / "A source: Y").
- `dbOnly` (default `false`) — hide the synthesized meta topics (negative ids — the
  agent's composed **Personal** bank, Track D). The Macros management page passes it
  (it edits DB rows only); the chat's selectors keep showing Personal.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `useSystemMacrosStore` (`stores/macroSetsStore`) | Zustand store | Source of `metaTopics`, `selectedMetaTopicId`, `aKeysMetaTopicId`, `isLoadingMetaTopics` plus actions `loadMetaTopics`, `selectMetaTopic`, `setAKeysDefault`; persists the selections surface-scoped (agent = bare keys, exa = `:exa` suffix) |
| `SystemMetaTopic` (`types/macros`) | Type | Shape of a meta-topic item |
| `Layers`, `ChevronDown` (`lucide-react`) | Icon components | Trigger icon, chevron indicator (rotates 180deg when open) |
| `useState`, `useEffect`, `useRef`, `useCallback` (`react`) | Hooks | Flyout open state, mount-time fetch, outside-click / Escape dismissal, memoized handlers |

## Usage Example

```tsx
import { TopicFlyoutButton } from '../components/features/agentInteraction/TopicFlyoutButton';

// The F selector (the MacroKeyboard compact row, after the M keys):
<TopicFlyoutButton size="sm" bank="f" iconOnly={true} dropdownUp={true} />

// The A selector (beside the A-key bank, same row):
<TopicFlyoutButton size="sm" bank="a" iconOnly={true} dropdownUp={true} />

// The Macros page (the pill form, custom label):
<TopicFlyoutButton size="sm" label="Select Meta" />
```

## State Used

- Local `useState`: `flyoutOpen` (boolean) — controls flyout visibility.
- Local `useRef`: `dropdownRef` — wrapper `div` ref used for outside-click detection.
- Store state (from `useSystemMacrosStore`): `metaTopics`, `isLoadingMetaTopics`, and the bank's active id — `selectedMetaTopicId` for `'f'`, `aKeysMetaTopicId` for `'a'` (the A-bank never reads the F/M selection).
- Store actions: `loadMetaTopics` (called on mount when `metaTopics` is empty and not already loading), `selectMetaTopic` (bank='f' option click), `setAKeysDefault` (bank='a' option click — select IS persist).
- Persistence: the store saves the F-selection under `cogitate_selected_meta_topic` and the A-source under `cogitate_akeys_meta_topic` — bare keys for the agent surface, `:exa`-suffixed for the Exa surface (`utils/macroSurface`).

## Flyout Behavior

- Trigger click toggles the flyout; it closes on option select, on outside `mousedown`, or on `Escape`.
- On mount, fetches meta-topics from the store if none are loaded yet.
- While `isLoadingMetaTopics`, shows a spinner + "Loading meta-topics...".
- When loaded with zero topics, shows "No meta-topics available — create one in the Macros page".
- The header is a state line: `F-Key Topic` / `A-Key Source`, then `Current: <name>` (or `none`).
- Each option row shows the topic name, a two-line-clamped description, and — on the selected row — a primary left-border highlight plus the tag `Active` (bank `'f'`) or `Source` (bank `'a'`). There is no default-star control.
- ARIA: the trigger carries `aria-expanded` / `aria-haspopup="listbox"` and an aria-label that reads the state (`F topic: X` / `A source: Y` / `none`); the flyout is `role="listbox"` with `role="option"` items and `aria-selected`. The DaisyUI tooltip repeats the same state readout.

## Related Components

- `MacroKeyboard` — `frontend/src/components/features/agentInteraction/MacroKeyboard.tsx` (renders the F selector after the M group + the A selector beside the A-key bank — both `iconOnly` + `dropdownUp`; the afterAKeys slot carries the Exa ACP trio after the A selector)
- `Macros` page — `frontend/src/pages/Macros.tsx` (renders `<TopicFlyoutButton size="sm" label="Select Meta" />` — the pill form)
- Barrel export — `frontend/src/components/features/agentInteraction/index.ts`
- The selected meta-topic drives the macro keyboard's M-key / F-key display within the agent interaction feature.
