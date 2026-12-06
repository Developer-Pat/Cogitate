---
title: AttachmentService
type: atlas-service
path: frontend/src/services/domain/AttachmentService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# AttachmentService

**Path**: `frontend/src/services/domain/AttachmentService.ts`
**Type**: service — `class AttachmentService` (its base path is private) behind the singleton `attachmentService`

## Purpose

Files attached to a chat session: upload one or many, list, delete, hand out a download URL — plus the two
client-side helpers the composer uses to refuse a file before spending a request (`validateFile`,
`formatFileSize`).

**Every route is session-scoped**: `/api/v1/chat/{sessionId}/attachments…`. There is no session-less upload.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `uploadAttachment(sessionId: number, file: File)` | `POST /api/v1/chat/{sessionId}/attachments` (multipart `file`) | `AttachmentMetadata` |
| `uploadBatch(sessionId: number, files: File[])` | `POST /api/v1/chat/{sessionId}/attachments/batch` (multipart `files`) | `{ attachments, total }` |
| `listAttachments(sessionId: number)` | `GET /api/v1/chat/{sessionId}/attachments` | `{ attachments, total }` |
| `deleteAttachment(sessionId: number, attachmentId: number)` | `DELETE /api/v1/chat/{sessionId}/attachments/{id}` | `void` |
| `getDownloadUrl(sessionId, attachmentId)` | — | the path `/api/v1/chat/{sessionId}/attachments/{id}/download` |
| `validateFile(file)` | — | `{ valid, error? }` |
| `formatFileSize(bytes)` | — | `'N B' \| 'N.N KB' \| 'N.N MB'` |

```typescript
interface AttachmentMetadata {
  id: number; session_id: number
  original_filename: string; stored_filename: string
  file_type: string; file_size: number; file_path: string
  mime_type: string | null; created_at: string
}
```

## Data Flow / Notes

- **`sessionId` is the FIRST argument and a number**, not a trailing optional string — the id arrives from
  `IdService.toBackend()` at the call site.
- **Uploads go through `apiClient.upload()`**, which is what keeps `FormData` a multipart body; `post()` would
  JSON-stringify it into `{}`.
- **`validateFile` is the only gate, and it is client-side**: 10 MB ceiling and a fixed extension allowlist
  (`.md .txt .py .json .csv .yaml .yml .pdf .docx .xlsx .png .jpg .jpeg .gif .svg`). The extension is taken as the
  text after the last dot, lower-cased; a name with no dot yields `.undefined` and is refused.
- **`getDownloadUrl` returns a RELATIVE path** — it does not prepend `API_BASE_URL`, unlike every other route in
  this service. It resolves correctly only when the app is served from the backend's origin (or through the vite
  proxy).
- **Every data method returns `response.data!`** — a failure resolves `undefined` wearing the declared type rather
  than throwing (the comp 128 class), so a refused upload reaches the caller as a crash, not an error.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the four requests, `upload()` for the two multipart ones |

## Consumers

Two: `hooks/useAgentInteraction.ts` (uploads each staged file with `uploadAttachment`) and
`components/features/agentInteraction/ChatInterface.tsx` (`validateFile` on selection).

## Usage Example

```tsx
const check = attachmentService.validateFile(file)   // refuse early, no request
if (!check.valid) return setError(check.error)
const att = await attachmentService.uploadAttachment(sessionId, file)
```

## Related

- [[atlas/ui/services/domain/MessageService|MessageService]] — the message that carries the attachment ids
- [[atlas/ui/services/apiClient|apiClient]] — `upload()` and the multipart rule

## Deprecation / Obsolete Notes

Active — two consumers, both in the composer's path.
