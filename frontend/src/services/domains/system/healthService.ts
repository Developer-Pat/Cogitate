/**
 * Enhanced Health Service - System Domain
 *
 * Service abstraction layer for system health monitoring with proper domain boundaries.
 */

import { apiClient } from '@/services/apiClient';
import { frontendLoggingService } from '@/services/frontendLoggingService'
import type { ApiResponse, SystemHealth, SystemMetrics, ServiceStatus } from '@/types';

/**
 * Health Service Interface
 */
export interface IHealthService {
  getSystemHealth(): Promise<ApiResponse<SystemHealth>>;
  checkHealth(): Promise<ApiResponse<{ status: string; service: string }>>;
  getHealthMetrics(): Promise<ApiResponse<SystemMetrics>>;
  getSystemStatus(): Promise<ApiResponse<{ status: string; uptime: number; version: string; python_version: string; platform: string; environment: string; managed_by?: 'systemd' | 'launcher' }>>;
  getSystemInfo(): Promise<ApiResponse<Record<string, unknown>>>;
  getHealthServices(): Promise<ApiResponse<ServiceStatus[]>>;
  getServiceStatus(): Promise<ApiResponse<ServiceStatus[]>>;
  getSystemMetrics(): Promise<ApiResponse<SystemMetrics>>;
}

/** What `GET /api/v1/system/metrics` serves — its own shape, not the frontend's. */
interface ServedMetrics {
  cpu?: { usage?: unknown; cores?: unknown }
  memory?: { used_mb?: unknown; total_mb?: unknown; usage?: unknown }
  disk?: { used_gb?: unknown; total_gb?: unknown; usage?: unknown }
}

const MB = 1024 * 1024
const GB = 1024 * 1024 * 1024

const num = (value: unknown): number | undefined =>
  typeof value === 'number' && Number.isFinite(value) ? value : undefined

/**
 * Convert the served metrics into `SystemMetrics`, or return undefined.
 *
 * Undefined is the point: the old code filled this block with constants (8 cores, 16 GB, 500 GB,
 * 50%) when the read failed, so a fabricated machine and a measured one rendered identically.
 * Nothing here is derived — a member the backend does not serve stays absent.
 */
export function mapSystemMetrics(payload: unknown): SystemMetrics | undefined {
  const served = (payload ?? {}) as ServedMetrics
  const cpuUsage = num(served.cpu?.usage)
  const cores = num(served.cpu?.cores)
  const memoryTotal = num(served.memory?.total_mb)
  const memoryUsed = num(served.memory?.used_mb)
  const memoryUsage = num(served.memory?.usage)
  const diskTotal = num(served.disk?.total_gb)
  const diskUsed = num(served.disk?.used_gb)
  const diskUsage = num(served.disk?.usage)

  if ([cpuUsage, cores, memoryTotal, memoryUsed, memoryUsage, diskTotal, diskUsed, diskUsage]
    .some(value => value === undefined)) {
    return undefined
  }

  return {
    cpu: { usage: cpuUsage as number, cores: cores as number },
    memory: {
      total: (memoryTotal as number) * MB,
      used: (memoryUsed as number) * MB,
      usage: memoryUsage as number,
    },
    disk: {
      total: (diskTotal as number) * GB,
      used: (diskUsed as number) * GB,
      usage: diskUsage as number,
    },
  }
}

/**
 * Health Service Implementation
 */
class HealthService implements IHealthService {
  private readonly basePath = '/api/v1/health';
  private readonly systemPath = '/api/v1/system';

  /**
   * Get comprehensive system health status
   *
   * Three backend reads, three different shapes — `/health` answers a FLAT `{status}` (no envelope),
   * `/system/status` carries uptime + version, and `/system/metrics` carries the resource block in
   * MB/GB. Every member below is either measured or ABSENT: a failed read leaves its field out
   * rather than filling in a plausible-looking constant.
   */
  async getSystemHealth(): Promise<ApiResponse<SystemHealth>> {
    const [healthResponse, statusResponse, metricsResponse] = await Promise.all([
      apiClient.get<{ status?: string }>(this.basePath),
      apiClient.get<{ uptime?: number; version?: string }>(`${this.systemPath}/status`),
      apiClient.get<unknown>(`${this.systemPath}/metrics`)
    ]);

    // The liveness read is the one that can fail the call; a failure is reported, never dressed up.
    if (healthResponse.error) {
      return healthResponse as unknown as ApiResponse<SystemHealth>;
    }

    const served = healthResponse.data?.status;
    const status: SystemHealth['status'] =
      served === 'healthy' || served === 'degraded' || served === 'unhealthy' ? served : 'unknown';

    const data: SystemHealth = {
      status,
      timestamp: healthResponse.timestamp,
      uptime: statusResponse.data?.uptime,
      version: statusResponse.data?.version,
      metrics: mapSystemMetrics(metricsResponse.data),
    };

    return {
      data,
      status: healthResponse.status,
      timestamp: healthResponse.timestamp
    };
  }

  /**
   * Basic health check
   */
  async checkHealth(): Promise<ApiResponse<{ status: string; service: string }>> {
    return await apiClient.get<{ status: string; service: string }>(this.basePath);
  }

  /**
   * Get detailed health metrics
   *
   * `GET /system/metrics` answers its own shape (`used_mb`, `total_gb`, …); this method is the door
   * that converts it. A payload that does not match comes back as an ERROR rather than as an object
   * wearing the wrong type — every reader of `SystemMetrics` can then trust the fields it sees.
   */
  async getHealthMetrics(): Promise<ApiResponse<SystemMetrics>> {
    const response = await apiClient.get<unknown>(`${this.systemPath}/metrics`);
    if (response.error) {
      return response as unknown as ApiResponse<SystemMetrics>;
    }
    const metrics = mapSystemMetrics(response.data);
    if (!metrics) {
      return {
        error: {
          code: 'MALFORMED_METRICS',
          message: 'The metrics payload did not match the shape /system/metrics serves.',
          details: { payload: response.data },
          timestamp: new Date().toISOString(),
        },
        status: response.status,
        timestamp: response.timestamp,
      };
    }
    return { ...response, data: metrics };
  }

  /**
   * Get system status (uptime, version, platform)
   * Uses real backend endpoint /system/status
   */
  async getSystemStatus(): Promise<ApiResponse<{ status: string; uptime: number; version: string; python_version: string; platform: string; environment: string; managed_by?: 'systemd' | 'launcher' }>> {
    return await apiClient.get<{ status: string; uptime: number; version: string; python_version: string; platform: string; environment: string; managed_by?: 'systemd' | 'launcher' }>(`${this.systemPath}/status`);
  }

  /**
   * Get detailed system information
   * Uses real backend endpoint /system/info
   */
  async getSystemInfo(): Promise<ApiResponse<Record<string, unknown>>> {
    return await apiClient.get<Record<string, unknown>>(`${this.systemPath}/info`);
  }

  /**
   * Get health status of individual services
   *
   * There is NO backend endpoint for this. The method used to answer an empty list, which reads as
   * "zero services, all of them fine" — the false-success class. It reports the missing read instead;
   * a per-service list has to come from the surfaces that really have one (the provider availability
   * probe knows which local/cloud providers answer, and in what state).
   */
  async getHealthServices(): Promise<ApiResponse<ServiceStatus[]>> {
    frontendLoggingService.warning('healthService', 'getHealthServices(): no per-service health endpoint exists; reporting NOT_IMPLEMENTED rather than an empty list.')
    const timestamp = new Date().toISOString()
    return {
      error: {
        code: 'NOT_IMPLEMENTED',
        message: 'No per-service health endpoint exists — the service list cannot be read.',
        timestamp,
      },
      status: 501,
      timestamp
    }
  }

  /**
   * Get service status (alias for getHealthServices)
   */
  async getServiceStatus(): Promise<ApiResponse<ServiceStatus[]>> {
    return this.getHealthServices();
  }

  /**
   * Get system metrics (alias for getHealthMetrics)
   */
  async getSystemMetrics(): Promise<ApiResponse<SystemMetrics>> {
    return this.getHealthMetrics();
  }
}

// Create and export singleton instance
export const healthService: IHealthService = new HealthService();

// Export for dependency injection
export default healthService;