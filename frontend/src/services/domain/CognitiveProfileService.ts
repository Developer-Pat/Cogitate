/**
 * CognitiveProfileService - CRUD for cognitive pipeline configurations.
 *
 * Provides API client for managing cognitive profiles that bundle strategy
 * selectors and reference a memory profile.
 */

import { apiClient } from '../apiClient';
import { frontendLoggingService } from '../frontendLoggingService';

/** Cognitive profile data from the API */
export interface CognitiveProfile {
  id: number;
  name: string;
  description?: string | null;
  context_builder: string;
  executor: string;
  response_formatter: string;
  memory_profile_id?: number | null;
  memory_profile_name?: string | null;
  config?: Record<string, unknown> | null;
  is_builtin: boolean;
  created_at?: string | null;
  updated_at?: string | null;
}

/** One registered strategy of a pipeline component, with the backend's one-line wording. */
export interface StrategyOption {
  name: string;
  description?: string | null;
}

/** One pipeline slot (context builder, executor, …) and the strategies it accepts. */
export interface ComponentSlot {
  key: string;
  label: string;
  strategies: StrategyOption[];
}

/** The catalog the backend serves: the registries' own vocabularies. */
export interface ComponentCatalog {
  components: ComponentSlot[];
}

/** Payload for creating a cognitive profile */
export interface CognitiveProfileCreate {
  name: string;
  description?: string | null;
  context_builder?: string;
  executor?: string;
  response_formatter?: string;
  memory_profile_id?: number | null;
  config?: Record<string, unknown> | null;
}

/** Payload for updating a cognitive profile */
export interface CognitiveProfileUpdate {
  name?: string;
  description?: string | null;
  context_builder?: string;
  executor?: string;
  response_formatter?: string;
  memory_profile_id?: number | null;
  config?: Record<string, unknown> | null;
}

/**
 * CognitiveProfileService
 */
export class CognitiveProfileService {
  private basePath = '/api/v1/cognitive-profiles';
  /** The catalog is a sibling route, not a child of the profile path. */
  private catalogPath = '/api/v1/cognitive-pipeline/components';
  /** One fetch per session, shared by every consumer; reset on failure so a mount retries. */
  private catalogPromise: Promise<ComponentCatalog> | null = null;

  /**
   * Read the pipeline component catalog — what each slot accepts, as the backend
   * registries hold it.
   *
   * Cached: the vocabulary is static, and three surfaces render it (the profile table,
   * the pipeline inspector, the profile selector). A failed read is NOT cached, so the
   * next mount asks again rather than inheriting one bad moment for the whole session.
   */
  async getComponents(): Promise<ComponentCatalog> {
    if (!this.catalogPromise) {
      this.catalogPromise = this.fetchComponents().catch((error) => {
        this.catalogPromise = null;
        throw error;
      });
    }
    return this.catalogPromise;
  }

  private async fetchComponents(): Promise<ComponentCatalog> {
    try {
      const response = await apiClient.get<ComponentCatalog>(this.catalogPath);
      if (!response.error && response.data) {
        return response.data;
      }
      throw new Error(response.error?.message || 'Failed to fetch the component catalog');
    } catch (error) {
      frontendLoggingService.error('CognitiveProfileService', 'Failed to read the component catalog', error);
      throw error;
    }
  }

  /**
   * List all cognitive profiles.
   */
  async list(includeBuiltin: boolean = true): Promise<CognitiveProfile[]> {
    try {
      const params = includeBuiltin ? '' : '?include_builtin=false';
      const response = await apiClient.get<CognitiveProfile[]>(
        `${this.basePath}${params}`
      );
      if (!response.error && response.data) {
        return response.data;
      }
      throw new Error(response.error?.message || 'Failed to fetch cognitive profiles');
    } catch (error) {
      frontendLoggingService.error('CognitiveProfileService', 'Failed to list profiles', error);
      throw error;
    }
  }

  /**
   * Get a cognitive profile by ID.
   */
  async get(id: number): Promise<CognitiveProfile> {
    try {
      const response = await apiClient.get<CognitiveProfile>(`${this.basePath}/${id}`);
      if (!response.error && response.data) {
        return response.data;
      }
      throw new Error(response.error?.message || `Cognitive profile not found: ${id}`);
    } catch (error) {
      frontendLoggingService.error('CognitiveProfileService', `Failed to get profile ${id}`, error);
      throw error;
    }
  }

  /**
   * Create a new cognitive profile.
   */
  async create(data: CognitiveProfileCreate): Promise<CognitiveProfile> {
    try {
      const response = await apiClient.post<CognitiveProfile>(`${this.basePath}`, data);
      if (!response.error && response.data) {
        return response.data;
      }
      throw new Error(response.error?.message || 'Failed to create cognitive profile');
    } catch (error) {
      frontendLoggingService.error('CognitiveProfileService', 'Failed to create profile', error);
      throw error;
    }
  }

  /**
   * Update an existing cognitive profile.
   */
  async update(id: number, data: CognitiveProfileUpdate): Promise<CognitiveProfile> {
    try {
      const response = await apiClient.put<CognitiveProfile>(`${this.basePath}/${id}`, data);
      if (!response.error && response.data) {
        return response.data;
      }
      throw new Error(response.error?.message || `Failed to update cognitive profile: ${id}`);
    } catch (error) {
      frontendLoggingService.error('CognitiveProfileService', `Failed to update profile ${id}`, error);
      throw error;
    }
  }

  /**
   * Delete a cognitive profile.
   */
  async delete(id: number): Promise<void> {
    try {
      const response = await apiClient.delete(`${this.basePath}/${id}`);
      if (response.error) {
        throw new Error(response.error.message || `Failed to delete cognitive profile: ${id}`);
      }
    } catch (error) {
      frontendLoggingService.error('CognitiveProfileService', `Failed to delete profile ${id}`, error);
      throw error;
    }
  }
}

/** Singleton instance */
export const cognitiveProfileService = new CognitiveProfileService();
