---
title: settingsStore
type: atlas-store
path: frontend/src/stores/settingsStore.ts
confidence: high
verified: 2026-12-05
updated: 2026-12-05
tags: [type/store, domain/atlas-ui]
---
# settingsStore

**Path**: `frontend/src/stores/settingsStore.ts`
**Type**: store (Zustand, `devtools`; no `persist`)

## Purpose

The user-settings state, backed by the backend rather than browser storage. `loadSettings` fetches from `userSettingsService`, every update writes through to the backend, and `lastSyncedAt` records the last successful write. The store is the app's working copy; the backend is the source of truth.

The user key is the constant `DEFAULT_USER_KEY = 'default'`.

## State Shape

```typescript
interface SettingsState {
  settings: Settings          // from ../types/settings
  isLoading: boolean
  error: string | null
  lastSyncedAt: Date | null

  loadSettings: () => Promise<void>
  updateSettings: (updates: Partial<Settings>) => Promise<void>
  resetSettings: () => Promise<void>
  syncToBackend: () => Promise<void>
  clearError: () => void
}
```

`Settings` has three sections plus metadata:

| Section | Fields (initial values) |
|---|---|
| `general` | `language: 'en'`, `timeZone: 'UTC-5'`, `autoSave: true`, `showWelcomeScreen: false`, `enableAutoTitle: true`, `titleModelPreference: 'backend_default'`, `titleCustomModel: ''`, `showMacroIds: false`, `showPipelineIndicators: false` |
| `appearance` | `theme: 'auto'`, `fontSize: 16`, `compactMode: false`, `showAnimations: true`, `chatBubbleGhost: false`, `loudness: 'normal'`, `keepCommandBoxOpen: false` |
| `notifications` | `emailNotifications: true`, `pushNotifications: false`, `systemAlerts: true`, `agentStatusUpdates: true`, `errorReports: true`, `frequency: 'realtime'` |
| root | `lastUpdated` (ISO string), `version: '1.0.0'` |

## Actions

| Action | Behavior |
|---|---|
| `loadSettings()` | Sets `isLoading`; fetches the backend settings and **merges them over the current state section-by-section**, so fields the backend does not return keep their local defaults. On success sets `lastSyncedAt`; on failure stores `error` (the message is also logged). |
| `updateSettings(updates)` | Shallow-merges the patch into `settings`, bumps `lastUpdated`, writes the whole object to the backend, sets `lastSyncedAt`. The local write happens before the request, so a failed sync leaves the UI changed and only `error` set. |
| `resetSettings()` | Replaces state with a hard-coded default object, then writes it to the backend. Note: this default sets `showPipelineIndicators: true` while the initial state has `false`. |
| `syncToBackend()` | Manual write of the current settings; clears `error` on success. |
| `clearError()` | `error: null`. |

## Persistence

No `persist` middleware: nothing is kept in localStorage/sessionStorage, and a reload refetches from the backend. `devtools` is named `settings-store` and enabled only when `import.meta.env.DEV`, like the other stores.

## Selectors / Exports

- `useSettingsStore` (named) and a default export aliasing it.
- No selector helpers; consumers read fields inline.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `zustand` (`create`) | lib | Store factory |
| `zustand/middleware` (`devtools`) | lib | Devtools integration |
| `../services/userSettingsService` | service | Backend read/write (`getSettings` / `updateSettings`) |
| `../services/frontendLoggingService` | service | info/debug/error logging |
| `../types/settings` (`Settings`) | types | Settings shape |

## Usage Example

```tsx
const settings = useSettingsStore((s) => s.settings)
useSettingsStore.getState().updateSettings({ general: { ...settings.general, showMacroIds: true } })
```

## Consumers

- [[atlas/ui/pages/Settings]] — the editor: `settings`, `loadSettings`, `updateSettings`, `resetSettings`, `isLoading`, `error`, `lastSyncedAt`
- `App.tsx` — `appearance.loudness`, and `loadSettings` on boot
- `hooks/useUIStateBridge.ts` — `appearance.theme`
- `hooks/useAgentInteraction.ts`, `pages/ExaChat.tsx`, `pages/Sessions.tsx` — `general` at send/title time
- `components/features/agentInteraction/ExaPromptFlyout.tsx` — `appearance.keepCommandBoxOpen`
- `components/features/agentInteraction/ResponseStream.tsx` — `general.showPipelineIndicators`, `appearance.chatBubbleGhost`
- `components/features/cognitive/PipelineConfigTab.tsx` — `general.showPipelineIndicators`
- `pages/LocalServicesPage.tsx` — the whole `settings` object and `updateSettings`

[[atlas/ui/stores/notificationStore]] reads the notification config store, not this one.
