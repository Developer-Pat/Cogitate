/**
 * The server's upload limits — read, not copied.
 *
 * The server owns the caps and accepted types (Settings.max_upload_size,
 * max_attachment_size, max_audio_size, allowed_image_types, ...); the client
 * fetches them once from `GET /api/v1/settings/limits` so its pre-upload
 * checks follow the configuration instead of carrying stale copies. The
 * server remains the enforcer: when the limits cannot be fetched the client
 * lets the upload through and the server answers.
 */

import { apiClient } from './apiClient'

export interface ServerUploadLimits {
  max_upload_size: number
  max_attachment_size: number
  max_audio_size: number
  max_sound_upload_size: number
  allowed_image_types: string[]
  allowed_sound_types: string[]
  attachment_extensions: string[]
}

let cached: Promise<ServerUploadLimits | null> | null = null

/** Fetch the server's upload limits once per session; null when unreachable. */
export function getUploadLimits(): Promise<ServerUploadLimits | null> {
  if (!cached) {
    cached = apiClient
      .get<ServerUploadLimits>('/api/v1/settings/limits', {
        // A limits read is a courtesy probe, not a user request: it must not
        // feed the outage streak or the failure log.
        excludeFromOutageTracking: true,
      })
      .then((res) => (res.error || !res.data ? null : res.data))
      .catch(() => null)
  }
  return cached
}

/** Test seam: drop the cached fetch so the next call reads fresh. */
export function resetUploadLimitsCache(): void {
  cached = null
}

/** Human label for a MIME type: 'image/png' → 'PNG'. */
export function mimeLabel(mime: string): string {
  return (mime.split('/')[1] || mime).toUpperCase()
}
