/**
 * comp 116 — the health read reports what the backend measures, and nothing else.
 *
 * Three things this pins:
 *
 * 1. **The backend serves a FLAT health payload** (`{"status":"healthy"}`), not an envelope, and
 *    `/system/status` + `/system/metrics` carry the rest with a THIRD shape of their own
 *    (`used_mb`/`total_mb`, `used_gb`/`total_gb`). The assembly has to read those, not the envelope
 *    the old code looked for.
 * 2. **A failed or malformed metrics read yields NO metrics** — not 8 cores, 16 GB and 50%, which
 *    were constants a reader could not tell from measurements.
 * 3. **Fields the backend does not serve stay absent** (`memory.free`, `disk.free`, `network`,
 *    `loadAverage`) rather than being filled with zeros that read as measurements.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { healthService } from '../healthService'

const HEALTH = { status: 'healthy' }
const STATUS = {
  status: 'healthy',
  uptime: 8400.35,
  version: '0.1.0',
  platform: 'Linux',
  environment: 'development',
}
const METRICS = {
  cpu: { usage: 52.2, cores: 24 },
  memory: { used_mb: 13285.42, total_mb: 80509.41, usage: 16.5 },
  disk: { used_gb: 681.07, total_gb: 937.33, usage: 76.6 },
}

/** Answers each of the three reads from a URL-keyed table; `null` models a failed read. */
function stubBackend(reads: { health?: unknown; status?: unknown; metrics?: unknown }) {
  vi.stubGlobal('fetch', vi.fn((url: string) => {
    const path = String(url)
    if (path.includes('/system/metrics')) {
      return Promise.resolve(reads.metrics === null
        ? { ok: false, status: 500, json: async () => ({ detail: 'metrics exploded' }) }
        : { ok: true, status: 200, json: async () => reads.metrics ?? METRICS })
    }
    if (path.includes('/system/status')) {
      return Promise.resolve(reads.status === null
        ? { ok: false, status: 500, json: async () => ({ detail: 'status exploded' }) }
        : { ok: true, status: 200, json: async () => reads.status ?? STATUS })
    }
    return Promise.resolve({ ok: true, status: 200, json: async () => reads.health ?? HEALTH })
  }))
}

beforeEach(() => vi.clearAllMocks())
afterEach(() => vi.unstubAllGlobals())

describe('healthService.getSystemHealth — the assembly', () => {
  it('reads the flat health payload and assembles status, uptime and version', async () => {
    stubBackend({})

    const res = await healthService.getSystemHealth()

    expect(res.data?.status).toBe('healthy')
    expect(res.data?.uptime).toBe(8400.35)
    expect(res.data?.version).toBe('0.1.0')
  })

  it('maps the served metrics into bytes without inventing fields', async () => {
    stubBackend({})

    const res = await healthService.getSystemHealth()
    const metrics = res.data?.metrics

    expect(metrics?.cpu).toEqual({ usage: 52.2, cores: 24 })
    expect(metrics?.memory.total).toBeCloseTo(80509.41 * 1024 * 1024, 0)
    expect(metrics?.memory.used).toBeCloseTo(13285.42 * 1024 * 1024, 0)
    expect(metrics?.memory.usage).toBe(16.5)
    expect(metrics?.disk.total).toBeCloseTo(937.33 * 1024 ** 3, 0)

    // Not served by /system/metrics: these must be ABSENT, not zero.
    expect(metrics?.memory.free).toBeUndefined()
    expect(metrics?.disk.free).toBeUndefined()
    expect(metrics?.cpu.loadAverage).toBeUndefined()
    expect(metrics?.network).toBeUndefined()
  })

  it('reports no metrics at all when the metrics read fails — never the old constants', async () => {
    stubBackend({ metrics: null })

    const res = await healthService.getSystemHealth()

    expect(res.data?.metrics).toBeUndefined()
    // The invented machine — 8 cores, 16 GB, 500 GB, 50% — must not appear anywhere in the payload.
    const serialised = JSON.stringify(res.data)
    expect(serialised).not.toContain('cores')
    expect(serialised).not.toContain('16000000000')
    expect(serialised).not.toContain('500000000000')
  })

  it('reports no uptime or version when the status read fails', async () => {
    stubBackend({ status: null })

    const res = await healthService.getSystemHealth()

    expect(res.data?.status).toBe('healthy')
    expect(res.data?.uptime).toBeUndefined()
    expect(res.data?.version).toBeUndefined()
  })

  it('treats a malformed metrics payload as unmeasured, not as zeros', async () => {
    stubBackend({ metrics: { cpu: { usage: 4 } } })

    const res = await healthService.getSystemHealth()

    expect(res.data?.metrics).toBeUndefined()
  })
})

describe('healthService.getHealthMetrics — the conversion door', () => {
  it('converts the served MB/GB into the typed bytes shape', async () => {
    stubBackend({})

    const res = await healthService.getHealthMetrics()

    expect(res.error).toBeUndefined()
    expect(res.data?.memory.total).toBeCloseTo(80509.41 * 1024 * 1024, 0)
    expect(res.data?.disk.usage).toBe(76.6)
  })

  it('reports a malformed payload instead of returning it as SystemMetrics', async () => {
    stubBackend({ metrics: { cpu: { usage: 1 } } })

    const res = await healthService.getHealthMetrics()

    expect(res.error?.code).toBe('MALFORMED_METRICS')
    expect(res.data).toBeUndefined()
  })
})

describe('healthService.getHealthServices — no endpoint', () => {
  it('reports the missing endpoint instead of an empty list that reads as "all fine"', async () => {
    const res = await healthService.getHealthServices()

    expect(res.error?.code).toBe('NOT_IMPLEMENTED')
    expect(res.data).toBeUndefined()
  })
})
