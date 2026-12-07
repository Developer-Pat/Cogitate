/**
 * SystemDiagnosticsService Unit Tests
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'
import { SystemDiagnosticsService } from '../SystemDiagnosticsService'
import type { ApiResponse } from '@/types'

// Mock apiClient
vi.mock('@/services/apiClient', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn()
  }
}))

// Mock frontendLoggingService
vi.mock('@/services/frontendLoggingService', () => ({
  frontendLoggingService: {
    info: vi.fn(),
    error: vi.fn(),
    debug: vi.fn(),
    warning: vi.fn()
  }
}))

// Mock traceService
vi.mock('../TraceService', () => ({
  traceService: {
    trace: vi.fn()
  }
}))

describe('SystemDiagnosticsService', () => {
  let service: SystemDiagnosticsService

  beforeEach(() => {
    vi.clearAllMocks()
    service = new SystemDiagnosticsService()
    service.stopMetricsSync()
    service.clearMetrics()
    service.clearDiagnostics()
  })

  describe('getMetrics', () => {
    it('should return empty array when no metrics', () => {
      const metrics = service.getMetrics()
      expect(metrics).toHaveLength(0)
    })

    it('should return cached metrics', () => {
      service.clearMetrics()
      const metrics = service.getMetrics()
      expect(metrics).toEqual([])
    })
  })

  describe('getDiagnostics', () => {
    it('should return empty array when no diagnostics', () => {
      const diagnostics = service.getDiagnostics()
      expect(diagnostics).toHaveLength(0)
    })
  })

  describe('subscribeToMetrics', () => {
    it('should call callback immediately with current metrics', () => {
      const callback = vi.fn()
      service.subscribeToMetrics(callback)
      expect(callback).toHaveBeenCalledTimes(1)
      expect(callback).toHaveBeenCalledWith([])
    })

    it('should return unsubscribe function', () => {
      const callback = vi.fn()
      const unsubscribe = service.subscribeToMetrics(callback)
      
      expect(callback).toHaveBeenCalledTimes(1)
      unsubscribe()
    })
  })

  describe('subscribeToDiagnostics', () => {
    it('should call callback immediately with current diagnostics', () => {
      const callback = vi.fn()
      service.subscribeToDiagnostics(callback)
      expect(callback).toHaveBeenCalledTimes(1)
      expect(callback).toHaveBeenCalledWith([])
    })
  })

  describe('runDiagnostics', () => {
    it('should run all diagnostics and update cache', async () => {
      const { apiClient } = await import('@/services/apiClient')
      vi.mocked(apiClient.post).mockResolvedValue({
        data: {
          results: [
            {
              id: '1',
              name: 'Database Check',
              status: 'pass' as const,
              message: 'Database connected',
              timestamp: new Date().toISOString()
            }
          ]
        }
      } as unknown as ApiResponse<unknown>)

      const results = await service.runDiagnostics()
      
      expect(results).toHaveLength(1)
      expect(apiClient.post).toHaveBeenCalledWith('/api/v1/diagnostics/run')
    })

    // apiClient RESOLVES {error} and never throws — the refusal must surface, not the old cache.
    it('should reject with the server message when the run is refused', async () => {
      const { apiClient } = await import('@/services/apiClient')
      vi.mocked(apiClient.post).mockResolvedValue({
        error: { code: 'HTTP_500', message: 'psutil unavailable', timestamp: new Date().toISOString() },
        status: 500,
        timestamp: new Date().toISOString()
      } as unknown as ApiResponse<unknown>)

      await expect(service.runDiagnostics()).rejects.toThrow('psutil unavailable')
    })
  })

  describe('loadMetrics', () => {
    it('should load metrics from backend', async () => {
      const { apiClient } = await import('@/services/apiClient')
      vi.mocked(apiClient.get).mockResolvedValue({
        data: {
          metrics: [
            {
              name: 'CPU Usage',
              value: 45,
              unit: '%',
              status: 'healthy' as const,
              threshold: 80,
              trend: 'stable' as const,
              timestamp: new Date().toISOString()
            }
          ]
        }
      } as unknown as ApiResponse<unknown>)

      await service.loadMetrics()
      
      const metrics = service.getMetrics()
      expect(metrics).toHaveLength(1)
      expect(metrics[0].name).toBe('CPU Usage')
    })

    it('should reject with the server message when the read is refused', async () => {
      const { apiClient } = await import('@/services/apiClient')
      vi.mocked(apiClient.get).mockResolvedValue({
        error: { code: 'HTTP_503', message: 'Metrics unavailable', timestamp: new Date().toISOString() },
        status: 503,
        timestamp: new Date().toISOString()
      } as unknown as ApiResponse<unknown>)

      await expect(service.loadMetrics()).rejects.toThrow('Metrics unavailable')
    })
  })

  // comp 135: the constructor used to start the poll, so importing the module started a timer.
  describe('construction', () => {
    it('starts no metrics poll — the consumer owns the lifecycle', () => {
      vi.useFakeTimers()
      const loadSpy = vi.spyOn(SystemDiagnosticsService.prototype, 'loadMetrics')
      const fresh = new SystemDiagnosticsService()

      vi.advanceTimersByTime(30001)

      expect(loadSpy).not.toHaveBeenCalled()
      fresh.destroy()
      loadSpy.mockRestore()
      vi.useRealTimers()
    })

    it('polls once startMetricsSync is called', () => {
      vi.useFakeTimers()
      const loadSpy = vi.spyOn(SystemDiagnosticsService.prototype, 'loadMetrics').mockResolvedValue()
      const fresh = new SystemDiagnosticsService()

      fresh.startMetricsSync()
      vi.advanceTimersByTime(10001)

      expect(loadSpy).toHaveBeenCalledTimes(1)
      fresh.destroy()
      loadSpy.mockRestore()
      vi.useRealTimers()
    })
  })

  describe('getStatus', () => {
    it('should return service status', () => {
      const status = service.getStatus()
      
      expect(status).toHaveProperty('metricCount')
      expect(status).toHaveProperty('diagnosticCount')
      expect(status).toHaveProperty('metricSubscriberCount')
      expect(status).toHaveProperty('diagnosticSubscriberCount')
      expect(status).toHaveProperty('isLoading')
      expect(status).toHaveProperty('lastSyncTime')
    })
  })

  describe('destroy', () => {
    it('should stop metrics sync and clear subscribers', () => {
      const callback = vi.fn()
      service.subscribeToMetrics(callback)
      service.subscribeToDiagnostics(callback)
      
      service.destroy()
      
      const status = service.getStatus()
      expect(status.metricSubscriberCount).toBe(0)
      expect(status.diagnosticSubscriberCount).toBe(0)
    })
  })
})
