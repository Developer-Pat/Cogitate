---
title: Profile Service
type: atlas-service
path: frontend/src/services/domain/ProfileService.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# Profile Service

**Path**: `frontend/src/services/domain/ProfileService.ts`
**Type**: service — `class ProfileService` behind the singleton `profileService`

## Purpose

The frontend's one home for **agent profiles** (the backend calls them agents): an in-memory cache, a
subscriber push, backend sync, profile CRUD with its lifecycle (archive, restore, reset memory, hard
delete), image upload, model and template reads, and an application-level form-state slot so unsaved
edits survive switching profiles. It is decoupled from React and Zustand — consumers subscribe, the
service notifies.

## Exported API

```typescript
export class ProfileService {
  // cache reads
  getProfiles(): Profile[]                     // a copy of the cached list
  getProfile(profileId: string): Profile | null
  get budgetCeiling(): number | null           // the ceiling the server last served

  // subscription
  subscribe(cb: ProfileSubscriber): () => void  // fires immediately with the current list

  // backend sync
  async loadFromBackend(): Promise<void>        // GET /api/v1/agents?page=1&page_size=100
  startBackgroundSync(): void                   // 60 s interval; page-owned
  stopBackgroundSync(): void
  destroy(): void                               // stop + clear subscribers

  // CRUD + lifecycle
  async createProfile(data: ProfileCreate): Promise<Profile>
  async updateProfile(profileId: string, updates: ProfileUpdate): Promise<void>
  async deleteProfile(profileId: string): Promise<Record<string, unknown> | null>   // returns the archive report
  async hardDeleteProfile(profileId: string): Promise<Record<string, unknown> | null>
  async resetMemory(profileId: string): Promise<Record<string, unknown> | null>
  async listDeleted(): Promise<Array<Record<string, unknown>>>
  async restoreProfile(profileId: string): Promise<boolean>
  async uploadProfileImage(profileId: string, file: File): Promise<string>
  async duplicateAgent(agentId: string): Promise<Profile>

  // models + templates ([] / '' on error)
  async getOllamaModels(): Promise<OllamaModel[]>
  async getTemplates(): Promise<SystemPromptTemplate[]>
  async applyTemplate(templateId: string, variables: Record<string, string>): Promise<string>

  // conversion
  convertProfileToAgent(profile: Profile): Agent

  // state
  clearAll(): void
  getStatus(): { profileCount: number; subscriberCount: number; isLoading: boolean; lastSyncTime: Date | null }

  // form-state slot
  saveFormState(profileId: string | null, formData: ProfileCreate | ProfileUpdate | null): void
  getFormState(profileId: string | null): ProfileFormState
  clearFormState(): void
  hasUnsavedChanges(): boolean

  // deprecated (kept for the surviving backend endpoints; no callers)
  async dismissAgentHealth(agentId: string | number): Promise<void>
  async undismissAgentHealth(agentId: string | number): Promise<void>
}
export const profileService = new ProfileService()
```

## Endpoints

| Method | Path | Used by |
|---|---|---|
| GET | `/api/v1/agents?page=1&page_size=100` | `loadFromBackend` |
| POST | `/api/v1/agents` | `createProfile` |
| PUT | `/api/v1/agents/{id}` | `updateProfile` |
| DELETE | `/api/v1/agents/{id}` | `deleteProfile` (soft — archives; the body is the report) |
| DELETE | `/api/v1/agents/{id}?hard=true` | `hardDeleteProfile` |
| POST | `/api/v1/agents/{id}/restore` | `restoreProfile` |
| GET | `/api/v1/agents/deleted` | `listDeleted` |
| POST | `/api/v1/agents/{id}/reset-memory` | `resetMemory` |
| POST | `/api/v1/agents/{id}/duplicate` | `duplicateAgent` |
| POST | `/api/v1/agents/{id}/image` | `uploadProfileImage` (multipart `file`) |
| GET | `/api/v1/agents/system-templates` | `getTemplates` |
| POST | `/api/v1/agents/system-templates/apply` | `applyTemplate` |
| GET | `/api/v1/providers/ollama/models` | `getOllamaModels` |
| POST / DELETE | `/api/v1/agents/{id}/health/dismiss` | deprecated pair |

## Data Flow / Notes

- **The constructor starts nothing.** The background sync is page-owned: `pages/AgentProfiles.tsx`
  starts it on mount and stops it on unmount. The interval is 60 s and **skips a hidden document** —
  a backgrounded tab neither syncs nor logs.
- **`loadFromBackend` replaces the whole cache** and notifies; a second call while one is in flight
  returns immediately (`isLoading` guard); a failure logs and **rethrows**.
- **The sampling declaration is carried, never invented.** `convertToProfile` reads
  `declaredSampling(parameters)` and yields `undefined` when the row declares none; `createProfile`
  sends `parameters: null` when nothing was declared; `updateProfile` treats an explicit `null` as
  "clear it" (`'parameters' in updates`) while an absent key leaves the row untouched. The same
  passthrough applies to `llm_spec`, whose `output_budget`/`budget_ceiling` the page renders as the
  server's numbers, and to `tool_record` (the per-agent tool read-out).
- **Image URLs stay relative** (`/static/<name>.png`): `convertToProfile` keeps what the row carries,
  and `updateProfile` strips any origin before saving so a dev origin cannot round-trip into the DB.
  `uploadProfileImage` accepts PNG/JPEG/WebP only and returns the stored URL.
- **The delete pair reads the envelope, and a refusal throws BEFORE the cache is touched.** `deleteProfile`
  rejects with the server's message and leaves the row in the cache; on a 2xx it drops the id, notifies,
  and returns the DELETE body as the archive report (`null` when the body is empty). An id absent from the
  cache returns `null` without a request. `hardDeleteProfile` follows the same order — refuse first, then
  drop the row from the active cache. `restoreProfile` rejects on a refused restore instead of returning
  `false` into a caller with no else branch; on a 2xx it reloads the pool and resolves `true`.
- **Reads that may fail softly return nothing rather than throwing**: `getOllamaModels` → `[]`,
  `getTemplates` → `[]`, `applyTemplate` → `''`. CRUD failures throw `Error(<the server's detail>)` read
  from the response envelope. `duplicateAgent` and `createProfile` prepend the new profile; `updateProfile` rebuilds the
  entry **from the response**, not from the request.
- **`budgetCeiling` is a served value, not a constant**: `convertToProfile` remembers each row's
  `budget_ceiling` (it rides on every agent read), and the getter is `null` until one has been seen.
- `convertProfileToAgent` maps the snake_case `health` block to camelCase and carries the declared
  sampling as `temperature`/`topP` — both `undefined` when the profile declares nothing.
- The form-state slot holds one profile's unsaved edits; `getFormState(otherId)` returns an empty
  state, which is how switching profiles discards nothing and shows nothing.
- Two module-level helpers are exported beside the class: `archiveFolderName(archivedPath)` (the
  folder name out of an archive path) and `budgetReasonLabel(reason)` (the readable label for the
  budget resolver's reason code) — both pure, both used by the profile list and detail surfaces.
- `dismissAgentHealth` / `undismissAgentHealth` carry `DEPRECATED(2026-09-17)` — their only caller was
  removed; the backend endpoints remain.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | every request, including `upload` |
| `frontendLoggingService` | `../frontendLoggingService` | debug/info/error across sync and CRUD |
| `Agent` | `@/types/agentInteraction` | the output type of `convertProfileToAgent` |

## Consumers

Six files import the singleton (measured across `frontend/src`, `__tests__` excluded):

| Consumer | Methods |
|---|---|
| `pages/AgentProfiles.tsx` | `loadFromBackend`, `subscribe`, `startBackgroundSync`, `stopBackgroundSync`, `createProfile`, `updateProfile`, `deleteProfile`, `hardDeleteProfile`, `listDeleted`, `restoreProfile`, `duplicateAgent`, `uploadProfileImage`, `getProfile` |
| `components/AgentProfiles/ProfileDetail.tsx` | `getTemplates`, `applyTemplate`, `saveFormState`, `getFormState`, `clearFormState`, `budgetCeiling`, `resetMemory` |
| `components/AgentProfiles/ProfileImageUpload.tsx` | `uploadProfileImage` |
| `components/AgentProfiles/ProfileList.tsx` | `duplicateAgent` |
| `components/AgentProfiles/PackageTab.tsx` | `loadFromBackend` |
| `services/domain/AgentService.ts` | `loadFromBackend`, `getProfiles`, `convertProfileToAgent`, `clearAll` |

Sibling services, not this one:

- `services/domain/AgentService.ts` — selection/persistence over this service (the class, instantiated
  per consumer; see [[atlas/ui/services/domain/AgentService|AgentService]]).
- `services/agentService.ts` (root) — a legacy object literal re-exported as `legacyAgentService`;
  no direct consumers.
- `services/domains/llm/agentService.ts` — `IAgentService` (lifecycle, metrics, CRUD by hook), consumed
  only by `hooks/useAgents.ts`, whose hook family has no caller.

## Usage Example

```ts
const unsubscribe = profileService.subscribe(setProfiles)   // fires immediately with the cache
await profileService.loadFromBackend()

const created = await profileService.createProfile({
  id: '', name: 'Researcher', description: '',
  provider: 'ollama', model: 'llama3.1',
  system_prompt: 'You are a research assistant.',
  tools: [], memory: false, cognitive_profile_id: 2,
})

const report = await profileService.deleteProfile(created.id)   // the archive report, or null
unsubscribe()
```

## Related

- [[atlas/ui/services/domain/AgentService|AgentService]] — selection layer built on this cache
- [[atlas/ui/pages/AgentProfiles|AgentProfiles]] — the page that owns the sync lifecycle

## Deprecation / Obsolete Notes

Active — six consumers, one singleton. `dismissAgentHealth`/`undismissAgentHealth` are deprecated with
no callers; the rest of the surface is in use.
