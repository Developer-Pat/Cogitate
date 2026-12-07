/**
 * comp 121 — the scheduler's reads report the truth.
 *
 * The service answered three failures with a plausibly-shaped object:
 *
 *   - a 404 (the backend's "this provider has no schedule") came back as
 *     `{ sync_interval_hours: 24, sync_enabled: false, last_sync_status: 'idle' }` — a schedule the
 *     user never set;
 *   - any other failure came back as that same object, so a broken read and an unconfigured provider
 *     rendered identically;
 *   - `runSync`'s failure came back as a `status: 'error'` SYNC RESULT, which reads as a run that
 *     happened and failed rather than one that never started.
 *
 * 404 means "not configured" and is the ONE case that is not an error; everything else throws so the
 * caller's error state is real.
 */

import { describe, it, expect, vi, afterEach } from 'vitest'
import { schedulerService } from '../schedulerService'

const SCHEDULE = {
  provider_id: 2,
  sync_interval_hours: 168,
  last_sync_at: '2026-10-08T17:34:40.460219',
  next_sync_at: '2026-10-15T17:34:40.460219',
  sync_enabled: true,
  last_sync_status: 'success',
}

const STATUS = {
  provider_id: 2,
  status: 'pending',
  message: 'Sync is due',
  models_synced: 0,
  last_sync_at: '2026-10-08T17:34:40.460219',
  next_sync_at: '2026-10-15T17:34:40.460219',
}

function stubFetch(status: number, body: unknown) {
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  })))
}

afterEach(() => vi.unstubAllGlobals())

describe('schedulerService.getSyncSchedule', () => {
  it('returns the served schedule', async () => {
    stubFetch(200, SCHEDULE)

    const schedule = await schedulerService.getSyncSchedule(2)

    expect(schedule).toEqual(SCHEDULE)
  })

  it('reports "not configured" as null — never as a 24h schedule the user did not set', async () => {
    stubFetch(404, { detail: 'Sync schedule for provider 3 not found' })

    const schedule = await schedulerService.getSyncSchedule(3)

    expect(schedule).toBeNull()
  })

  it('throws on a failed read instead of answering a schedule', async () => {
    stubFetch(500, { detail: 'boom' })

    await expect(schedulerService.getSyncSchedule(3)).rejects.toThrow(/boom/)
  })

  it('refuses an invalid provider id rather than answering mock data', async () => {
    await expect(schedulerService.getSyncSchedule(0)).rejects.toThrow(/provider id/i)
  })
})

describe('schedulerService.getSyncStatus', () => {
  it('returns the served status', async () => {
    stubFetch(200, STATUS)

    const status = await schedulerService.getSyncStatus(2)

    expect(status.status).toBe('pending')
    expect(status.message).toBe('Sync is due')
  })

  it('throws on a failed read instead of answering "idle"', async () => {
    stubFetch(500, { detail: 'status exploded' })

    await expect(schedulerService.getSyncStatus(2)).rejects.toThrow(/status exploded/)
  })
})

describe('schedulerService.runSync', () => {
  it('throws when the run could not start, rather than returning a fake failed result', async () => {
    stubFetch(500, { detail: 'cannot reach provider' })

    await expect(schedulerService.runSync(2)).rejects.toThrow(/cannot reach provider/)
  })

  it('returns the served result on success', async () => {
    stubFetch(200, { ...STATUS, status: 'ok', message: 'Synced 12 models', models_synced: 12 })

    const result = await schedulerService.runSync(2)

    expect(result.models_synced).toBe(12)
  })
})
