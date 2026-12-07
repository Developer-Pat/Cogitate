/**
 * SoundsService — the notification-sound assets (Assets → Sounds).
 *
 * Lists, uploads, deletes, restores the curated set
 * (GET/POST/DELETE /api/v1/sounds) — the wav-assets catalog
 * (the images-store pattern).
 */

import { apiClient, API_BASE_URL } from '../apiClient';

/**
 * THE ONE-BASE SOUND RESOLVER (2026-08-30, the user's no-sound
 * report): the playable bytes ride the API — the OLD /sounds static
 * mount was ripped out (the SPA-route collision) and the container
 * still played the dead path (the HTML fallback -> silent failures).
 * Every play site builds the URL HERE.
 */
export const soundFileUrl = (filename: string): string =>
  `${API_BASE_URL}/api/v1/sounds/${encodeURIComponent(filename)}/file`;

export interface SoundAsset {
  filename: string;
  url: string;
  size: number;
  mime: string;
  created_at: number;
  is_curated?: boolean;
  is_configured?: boolean;
}

export interface SoundListResponse {
  sounds: SoundAsset[];
  total: number;
  page: number;
  page_size: number;
}

export interface SoundUploadResult {
  filename: string;
  url: string;
  size: number;
}

export class SoundsService {
  private basePath = '/api/v1/sounds';

  async listSounds(
    page = 1,
    pageSize = 50,
    curated: 'all' | 'true' | 'false' = 'all',
    sortBy: 'filename' | 'size' | 'created_at' = 'filename',
    sortDir: 'asc' | 'desc' = 'asc',
  ): Promise<SoundListResponse> {
    const resp = await apiClient.get<SoundListResponse>(
      `${this.basePath}?page=${page}&page_size=${pageSize}&curated=${curated}&sort_by=${sortBy}&sort_dir=${sortDir}`
    );
    return resp.data as SoundListResponse;
  }

  async uploadSound(file: File): Promise<SoundUploadResult> {
    const form = new FormData();
    form.append('file', file);
    // THE MULTIPART HELPER (comp 134): `apiClient.post` JSON-stringifies every body, so a FormData sent
    // through it reached the backend as the string "{}" under a multipart content type with no boundary —
    // `upload_sound(file: UploadFile)` never received a part. `upload()` is the helper that sends the
    // FormData intact (the client sets the header + boundary from it).
    const resp = await apiClient.upload<SoundUploadResult>(`${this.basePath}/upload`, form);
    // THE ENVELOPE (comp 134): apiClient resolves `{error}`, so the caller must refuse rather than hand
    // back `undefined` under a non-optional type — the page toasted "Uploaded" per file over this.
    if (resp.error) {
      throw new Error(resp.error.message);
    }
    if (!resp.data) {
      throw new Error('The server accepted the upload but returned no result');
    }
    return resp.data;
  }

  async deleteSound(filename: string): Promise<void> {
    await apiClient.delete(`${this.basePath}/${encodeURIComponent(filename)}`);
  }

  async restoreCurated(): Promise<{ restored: string[]; skipped: number; total: number }> {
    const resp = await apiClient.post(`${this.basePath}/restore-curated`);
    return resp.data as { restored: string[]; skipped: number; total: number };
  }
}

export const soundsService = new SoundsService();
