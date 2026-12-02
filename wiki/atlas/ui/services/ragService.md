---
title: ragService
type: atlas-service
path: frontend/src/services/ragService.ts
confidence: high
verified: 2026-12-02
updated: 2026-12-02
tags: [type/service, domain/atlas-ui]
---
# ragService

**Path**: `frontend/src/services/ragService.ts`
**Type**: service (object singleton)

## Purpose
The RAG index's control surface — health and status, an ingest run (start, estimate
its cost, stop it, poll it), and clearing the index.

## Exported API
```typescript
export const ragService = {
  getStatus(): Promise<ApiResponse<RagStatusResponse>>
  triggerIngest(mode?, index_type?, dirs?): Promise<ApiResponse<IngestResponse>>
  estimateIngest(dirs?): Promise<ApiResponse<IngestEstimate>>
  cancelIngest(): Promise<ApiResponse<{ cancelled: boolean; status: string; job_id?: string; message?: string }>>
  clearIndex(): Promise<ApiResponse<{ cleared: boolean; documents: number; chunks: number }>>
  getIngestJobStatus(): Promise<ApiResponse<IngestJobStatusResponse>>
}
```

## Endpoints
`GET /api/v1/rag/status` · `POST /api/v1/rag/ingest` ·
`POST /api/v1/rag/ingest/estimate` · `POST /api/v1/rag/ingest/cancel` ·
`GET /api/v1/rag/ingest/status` · `POST /api/v1/rag/index/clear`

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| apiClient | services/apiClient.ts | Requests |
| ApiResponse | types | The response envelope |

## Consumers
- `pages/RagIndex.tsx` — the RAG Index page: status, Run, Rebuild
- `components/features/rag/IngestablesTab.tsx` — the Ingestables tab: what a run
  covers, what it costs, and how to stop it

## Data Flow / Notes
- `getIngestJobStatus` answers **404** when no job has been started; the caller
  polls it every 2–3 s while the status is `running`.
- `clearIndex` is refused while a job runs.
- `estimateIngest` counts the files under the chosen roots and estimates chunks
  and minutes — the Ingestables tab's numbers.
- The status payload carries the health config: ingestion roots, the embedding
  model, the index's width and the running stores' model.

## Related
- [[atlas/api/routers/rag|RAG — API]]
- [[atlas/ui/pages/RagIndex|RagIndex page]]
