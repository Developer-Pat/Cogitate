---
title: useDefaultProvider
type: atlas-hook
path: frontend/src/hooks/useDefaultProvider.ts
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---
# useDefaultProvider

**Path**: `frontend/src/hooks/useDefaultProvider.ts`
**Type**: hook

## Purpose
Default provider management — load, set, and lazily initialize the app's default provider.

## Exported API
```typescript
export const useDefaultProvider = () => ({
  defaultProvider, loading, error,
  refreshDefaultProvider, setDefaultProvider, initializeDefaultProvider,
})
```
`setDefaultProvider(providerId, model?)` and `initializeDefaultProvider()` both return a boolean
rather than throwing.

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| defaultProviderService | domains/providers/defaultProviderService.ts | Get/set/init default |

## Usage Example
```tsx
const { defaultProvider, setDefaultProvider } = useDefaultProvider()
```

## State / Data Flow
- Loads on mount; **a 404 is "no default configured yet"**, not an error — `defaultProvider` stays `null` and the UI offers the initialize action
- `setDefaultProvider` persists the choice and installs the returned record
- `initializeDefaultProvider` asks the backend to provision a default; when it reports a provider id it re-reads the full record, and returns whether it succeeded

## Related
- `components/features/setup/SetupDefaultModel.tsx` — the only consumer; it calls this hook and renders `DefaultProviderConfig` with the result