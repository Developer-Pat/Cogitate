---
title: useLocalStorage
type: atlas-hook
path: frontend/src/hooks/useLocalStorage.ts
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---
# useLocalStorage

**Path**: `frontend/src/hooks/useLocalStorage.ts`
**Type**: hook

## Purpose
Generic localStorage state hook — value + setter + remove with JSON serialization, a loading flag, and cross-tab propagation.

## Exported API
```typescript
export const useLocalStorage = <T>(key: string, defaultValue: T): UseLocalStorageReturn<T>
// → { value, setValue, removeValue, loading }
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| UseLocalStorageReturn | types/settings | Return type |
| frontendLoggingService | services | Logs a JSON parse/read/write failure and falls back to the default |

## Usage Example
```tsx
const { value, setValue } = useLocalStorage<Theme>('theme', 'light')
```

## State / Data Flow
- Starts at `defaultValue` with `loading: true`; the init effect reads storage (`JSON.parse`) and clears the flag — so the first render is always the default, never the stored value.
- `setValue` writes storage and state, then dispatches a synthetic `StorageEvent` so listeners in the SAME tab fire (the browser only fires the native event in other tabs).
- `removeValue` deletes the key and resets the value to `defaultValue`.
- A `storage` listener syncs a change made in another tab; a `null` `newValue` (a removal) resets to the default.
- A read or parse failure is logged and the key is treated as absent — it never throws.

## Related
- `hooks/useTheme.ts`, `hooks/useSettings.ts` — the consumers
- `[[dev-notes/agents/cognitive-hub|Cognitive hub]]` — the store that scopes its persistence separately