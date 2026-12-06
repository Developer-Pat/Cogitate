---
title: useModeMacros
type: atlas-hook
path: frontend/src/hooks/useModeMacros.ts
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---
# useModeMacros

**Path**: `frontend/src/hooks/useModeMacros.ts`
**Type**: hook (multi-export)

## Purpose
Macro-set loading for the Macros page — loads macro sets (system + mode macros), error handling, plus F-key lookup helpers.

## Exported API
```typescript
export function useModeMacros(
  _initialModeSlug?: string,          // deprecated — every macro is loaded globally
  options?: { autoLoad?: boolean; enableDebugLogging?: boolean },   // autoLoad defaults true
): { macros, isLoading, error, loadAllMacros, clearErrors, clearData }

export function useMacroByKey(key: string)  // one macro by its F-button key (F1-F5)
export function useMacroKeys()              // the keys that currently have macros
```
The state is the shared system-macros store, not local state — two components calling the hook see
the same list.

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| useSystemMacrosStore | stores/macroSetsStore.ts | Macro set state |
| frontendLoggingService | services | Logging |

## Usage Example
```tsx
const { macros, loadAllMacros } = useModeMacros()
const f1 = useMacroByKey('F1')
```

## State / Data Flow
- loadAllMacros fetches all sets into store; useMacroByKey looks up F1–F5 across them

## Related
- pages/Macros.tsx — primary consumer
- stores/macroSetsStore.ts