/**
 * The local-occupancy types + fetch (A3, 2026-09-09).
 */
import { apiClient } from '@/services/apiClient'

export type LocalDaemonState = 'healthy' | 'down-by-occupancy' | 'down'

export interface LocalDaemon {
  provider_id: number | null
  name: string
  display_name: string
  provider_type: string
  /** The adopt door's kind for this row: `ollama` or `llama` (a llama.cpp row may be `openai`). */
  kind: 'ollama' | 'llama'
  base_url: string | null
  state: LocalDaemonState
  /** What the daemon holds right now (llama.cpp router mode: the loaded/loading entries). */
  loaded_models: string[]
  /** What the daemon can run — ollama's pulled catalogue, llama.cpp router's whole list. */
  available_models: string[]
  /** The row's own `config.default_model` — the install's model once adopted, else ''. */
  default_model: string
}

export interface LocalOccupancy {
  daemons: LocalDaemon[]
  running: string[]
  generated_at: string
}

export async function fetchLocalOccupancy(): Promise<LocalOccupancy> {
  const response = await apiClient.get<LocalOccupancy>('/api/v1/providers/local/occupancy')
  if (!response.data) {
    throw new Error('The occupancy response was empty')
  }
  return response.data
}
