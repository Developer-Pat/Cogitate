---
title: uiStore
type: atlas-store
path: frontend/src/stores/uiStore.ts
confidence: high
verified: 2026-12-05
updated: 2026-12-05
tags: [type/store, domain/atlas-ui]
---
# uiStore

**Path**: `frontend/src/stores/uiStore.ts`
**Type**: store (Zustand, `persist`)

## Purpose

Window-level UI state: the sidebar's collapsed flag, theater mode, and the nav search box (whether it is unrolled and whether the caret has been requested). It is layout state, not preferences — the preference equivalents (`keepCommandBoxOpen`) live in the settings store.

## State Shape

```typescript
interface UIStore {
  sidebarCollapsed: boolean
  theaterModeActive: boolean
  navSearchOpen: boolean
  navSearchFocusPending: boolean

  toggleSidebar: () => void
  setTheaterMode: (active: boolean) => void
  toggleNavSearch: () => void
  openNavSearch: () => void
  closeNavSearch: () => void
  navSearchFocusSettled: () => void
}
```

Initial state: all four booleans `false`.

## Actions

| Action | Behavior |
|---|---|
| `toggleSidebar()` | Flips `sidebarCollapsed`. Logs before/after to the console. |
| `setTheaterMode(active)` | Sets `theaterModeActive`. |
| `toggleNavSearch()` | Flips `navSearchOpen` (the expander's own control). |
| `openNavSearch()` | One write: `sidebarCollapsed: false` **and** `navSearchOpen: true` and `navSearchFocusPending: true`. The app-wide Cmd/Ctrl+K hotkey calls this — a collapsed sidebar does not render the search section, so opening the box means expanding the rail in the same write. |
| `closeNavSearch()` | Sets `navSearchOpen: false`. Deliberately not the toggle: closing must not open a box whose flags are out of step. |
| `navSearchFocusSettled()` | Clears `navSearchFocusPending` after the section has focused its input. |

The focus signal is a **consumed flag**, not a counter: the section is unmounted while the sidebar is collapsed, so a fresh mount must see a pending request, and an old request must not re-fire.

## Persistence

`persist` under the key `cogitate-ui`, `createJSONStorage(() => localStorage)`.

`partialize` persists **only** `navSearchOpen`. `sidebarCollapsed` and `theaterModeActive` describe the current window's layout, and `navSearchFocusPending` is a one-shot signal that must not outlive the moment it was raised. localStorage (not sessionStorage) because the box's open state has to survive a new tab.

## Selectors / Exports

- `useUIStore` — the store.
- `useSidebarCollapsed()` — `state.sidebarCollapsed`.
- `useNavSearchOpen()` — `state.navSearchOpen`.

There is no `setSidebarCollapsed`; the only sidebar writer is `toggleSidebar`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `zustand` (`create`) | lib | Store factory |
| `zustand/middleware` (`persist`, `createJSONStorage`) | lib | localStorage persistence |

## Usage Example

```tsx
const collapsed = useSidebarCollapsed()
const openNavSearch = useUIStore((s) => s.openNavSearch)
```

## Related

- `App.tsx` — reads `sidebarCollapsed` and `toggleSidebar` for the shell; the hotkey listener is `NavSearchHotkey`, below
- `hooks/useUIStateBridge.ts` — bridges UI state
- `components/features/agentInteraction/NavSearchHotkey.tsx`, `NavSearchSection.tsx` — the app-wide open path and the section that answers the focus signal
- [[atlas/ui/components/features/agentInteraction/ChatInterface]] — reads sidebar/theater state
