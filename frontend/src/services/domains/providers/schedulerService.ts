/**
 * Scheduler Service - Phase 4
 *
 * Service for managing automatic model synchronization schedules.
 * Connects to backend API endpoints for scheduling operations.
 */

import { apiClient } from '@/services/apiClient';
import type {
  ISchedulerService,
  SyncScheduleResponse,
  SyncStatusResponse,
  SyncScheduleRequest,
} from '@/types/providers';
import { frontendLoggingService } from '@/services/frontendLoggingService';

/**
 * Scheduler Service Implementation
 */
class SchedulerService implements ISchedulerService {
  private readonly basePath = '/api/v1/providers/sync-schedule';

  /**
   * Get sync schedule for a provider.
   *
   * The backend answers 404 when the provider has no schedule — that is "not configured", not a
   * failure, and it is reported as `null`. Every OTHER failure throws, because a read that failed and
   * a provider with no schedule used to be the same fabricated `{24h, disabled, idle}` object.
   */
  async getSyncSchedule(providerId: number): Promise<SyncScheduleResponse | null> {
    if (!providerId) {
      throw new Error('Invalid provider ID: a schedule is read for a provider, and none was given.')
    }

    const response = await apiClient.get<SyncScheduleResponse>(`${this.basePath}/${providerId}`);

    if (response.status === 404) {
      return null;
    }
    if (response.error) {
      throw new Error(response.error.message);
    }
    if (!response.data) {
      throw new Error('The provider answered without a schedule body.');
    }

    return response.data;
  }

  /**
   * Set sync schedule for a provider
   */
  async setSyncSchedule(
    providerId: number,
    intervalHours: number
  ): Promise<SyncScheduleResponse> {
    if (!providerId || providerId === 0) {
      frontendLoggingService.warning('SchedulerService', 'Cannot set schedule for invalid providerId', { providerId })
      throw new Error('Invalid provider ID')
    }

    try {
      const request: SyncScheduleRequest = { sync_interval_hours: intervalHours };
      const response = await apiClient.post<SyncScheduleResponse>(
        `${this.basePath}/${providerId}`,
        request
      );

      if (response.error) {
        throw new Error(response.error.message);
      }

      return response.data!;
    } catch (error) {
      frontendLoggingService.error('SchedulerService', 'Failed to set sync schedule', { providerId, error })
      throw error
    }
  }

  /**
   * Disable automatic sync for a provider
   */
  async disableSync(providerId: number): Promise<void> {
    if (!providerId || providerId === 0) {
      frontendLoggingService.warning('SchedulerService', 'Cannot disable sync for invalid providerId', { providerId })
      throw new Error('Invalid provider ID')
    }

    try {
      const response = await apiClient.delete(`${this.basePath}/${providerId}`);

      if (response.error) {
        throw new Error(response.error.message);
      }
    } catch (error) {
      frontendLoggingService.error('SchedulerService', 'Failed to disable sync', { providerId, error })
      throw error
    }
  }

  /**
   * Run model synchronization now.
   *
   * A failure THROWS. It used to come back as `{status: 'error', message: 'Backend endpoint not
   * available'}` — a sync RESULT, which reads as a run that started and failed rather than one that
   * never started at all.
   */
  async runSync(providerId: number): Promise<SyncStatusResponse> {
    if (!providerId) {
      throw new Error('Invalid provider ID: a sync is run for a provider, and none was given.')
    }

    const response = await apiClient.post<SyncStatusResponse>(
      `${this.basePath}/${providerId}/run`
    );

    if (response.error) {
      throw new Error(response.error.message);
    }
    if (!response.data) {
      throw new Error('The provider answered without a sync result.');
    }

    return response.data;
  }

  /**
   * Get current sync status for a provider.
   *
   * The backend answers 200 for both states a provider can be in — `not_configured` when there is no
   * schedule, otherwise `ok` / `pending` / `disabled` / `error`. A failed read throws: it used to
   * answer `{status: 'idle', message: 'Backend not available'}`, which a reader sees as "nothing
   * scheduled" — the same thing a healthy provider with no schedule shows.
   */
  async getSyncStatus(providerId: number): Promise<SyncStatusResponse> {
    if (!providerId) {
      throw new Error('Invalid provider ID: a status is read for a provider, and none was given.')
    }

    const response = await apiClient.get<SyncStatusResponse>(
      `${this.basePath}/status/${providerId}`
    );

    if (response.error) {
      throw new Error(response.error.message);
    }
    if (!response.data) {
      throw new Error('The provider answered without a status body.');
    }

    return response.data;
  }
}

// Create and export singleton instance
export const schedulerService = new SchedulerService();

export default schedulerService;
