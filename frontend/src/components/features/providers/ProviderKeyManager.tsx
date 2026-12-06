/**
 * ProviderKeyManager — the API Keys tab of the Setup page.
 *
 * Single place to see/set/rotate/clear provider API keys. The app has ONE
 * key store: the project's gitignored .env, written by EnvKeyStore through
 * PUT /managed/{id}/key. Key source is surfaced per provider:
 *   env  — the key is in .env; rotate or clear it from this row
 *   none — no key; local providers (ollama) need none
 *
 * Backed by /api/v1/providers/managed/keys + PUT/DELETE /managed/{id}/key.
 */

import { useState, useEffect, useCallback } from 'react'
import { apiClient } from '@/services/apiClient'
import { providerLocationOf } from '@/utils/providerLocation'
import { useNotificationStore } from '@/stores/notificationStore'
import { frontendLoggingService } from '@/services/frontendLoggingService'
import { providerConfigService } from '@/services/domains/providers/providerConfigService'
import type { ProviderConfigCreate, ProviderConfigUpdate } from '@/types/providers'
import ProviderConfigModal from './ProviderConfigModal'

interface KeyStatus {
  provider_id: number
  provider_name: string
  provider_type: string
  key_source: 'env' | 'none'
  has_key: boolean
}

interface ProviderKeyManagerProps {
  loading?: boolean
  /** The class seam (2026-09-08, the A1 split): 'cloud' = hide the
   * keyless local rows on the cloud page. */
  location?: 'cloud' | 'local'
}

const SOURCE_LABEL: Record<string, { text: string; cls: string; hint: string }> = {
  env: { text: 'Env (.env)', cls: 'badge-info badge-outline', hint: 'The key is in the project .env (gitignored)' },
  none: { text: 'None', cls: 'badge-ghost', hint: 'No key — local providers need none' },
}

export default function ProviderKeyManager({ loading: _loading, location }: ProviderKeyManagerProps) {
  const [rows, setRows] = useState<KeyStatus[]>([])
  // The INSTALL's total, before the location filter — a local page with no local rows is not
  // an install with no providers, and must not be invited to create its first one.
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [editing, setEditing] = useState<KeyStatus | null>(null)
  const [keyInput, setKeyInput] = useState('')
  const [showKey, setShowKey] = useState(false)
  const [saving, setSaving] = useState(false)
  // THE FIRST PROVIDER (2026-11-21): this tab lists keys ON provider rows, so a fresh
  // install — no rows at all — had an empty table and no way to get the first one, while
  // the readiness item sent you to the Provider Dashboard instead. The row is created
  // here, with its key in the same form (the create payload carries api_key).
  const [adding, setAdding] = useState(false)
  const [creating, setCreating] = useState(false)

  const load = useCallback(async () => {
    try {
      setLoading(true)
      const resp = await apiClient.get<{ providers?: KeyStatus[] }>('/api/v1/providers/managed/keys')
      const all = resp.data?.providers ?? []
      // THE CLASS SEAM (2026-09-08, the A1 split): the local rows
      // are keyless by design — the cloud page filters them out
      // (the same derivation the backend uses).
      setTotal(all.length)
      setRows(location ? all.filter((r) => providerLocationOf(r) === location) : all)
    } catch (err) {
      frontendLoggingService.error('ProviderKeyManager', 'Failed to load key status', err)
      useNotificationStore.getState().addError('Load Failed', 'Could not load provider key status')
    } finally {
      setLoading(false)
    }
  }, [location])

  useEffect(() => { load() }, [load])

  const handleSave = async () => {
    if (!editing) return
    if (!keyInput.trim()) {
      useNotificationStore.getState().addError('Missing Key', 'Enter an API key')
      return
    }
    setSaving(true)
    try {
      await apiClient.put(`/api/v1/providers/managed/${editing.provider_id}/key`, {
        api_key: keyInput.trim(),
      })
      useNotificationStore.getState().addSuccess(
        'Key Saved',
        `${editing.provider_name}: API key written to .env`
      )
      setEditing(null)
      setKeyInput('')
      setShowKey(false)
      await load()
    } catch (err) {
      frontendLoggingService.error('ProviderKeyManager', 'Save failed', err)
      useNotificationStore.getState().addError(
        'Save Failed',
        err instanceof Error ? err.message : 'Could not store API key'
      )
    } finally {
      setSaving(false)
    }
  }

  const handleClear = async (row: KeyStatus) => {
    if (!window.confirm(`Clear the API key for "${row.provider_name}"? Its .env entry is removed — the provider then has no key.`)) return
    try {
      await apiClient.delete(`/api/v1/providers/managed/${row.provider_id}/key`)
      useNotificationStore.getState().addSuccess('Key Cleared', `${row.provider_name}: API key cleared`)
      await load()
    } catch (err) {
      frontendLoggingService.error('ProviderKeyManager', 'Clear failed', err)
      useNotificationStore.getState().addError(
        'Clear Failed',
        err instanceof Error ? err.message : 'Could not clear API key'
      )
    }
  }

  const sourceInfo = (s: string) => SOURCE_LABEL[s] ?? SOURCE_LABEL.none

  const handleCreate = async (config: ProviderConfigCreate | ProviderConfigUpdate) => {
    setCreating(true)
    const created = config as ProviderConfigCreate
    try {
      await providerConfigService.createProvider(created)
      useNotificationStore
        .getState()
        .addSuccess('Provider Added', `${created.name}: saved. Its key rides the row it belongs to.`)
      setAdding(false)
      await load()
    } catch (err) {
      frontendLoggingService.error('ProviderKeyManager', 'Create failed', err)
      useNotificationStore
        .getState()
        .addError('Add Failed', err instanceof Error ? err.message : 'Could not add the provider')
    } finally {
      setCreating(false)
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <h3 className="text-lg font-semibold text-base-content">Provider API Keys</h3>
        <p className="text-sm text-readout mt-0.5">
          Where each provider gets its key. Every key lives in the project's .env (gitignored) —
          the app's only key store; setting one rewrites its .env entry.
        </p>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-10">
          <span className="loading loading-spinner loading-md text-primary" />
        </div>
      ) : total === 0 ? (
        <div className="bg-base-200 rounded-lg border border-base-300 p-6 text-center space-y-3">
          <p className="text-sm text-readout">
            No provider on this install yet. A key belongs to a provider row, so the first one is
            made here — pick the type, fill the address if the type asks for one, then paste the key.
          </p>
          <button
            type="button"
            onClick={() => setAdding(true)}
            data-tip="Create the first provider and give it its key in one form"
            className="tooltip tooltip-top btn btn-primary btn-sm rounded-[var(--button-radius)]"
          >
            Add your first provider
          </button>
        </div>
      ) : (
        <div className="overflow-x-auto bg-base-200 rounded-lg border border-base-300">
          <table className="table table-sm">
            <thead>
              <tr className="text-readout">
                <th>Provider</th>
                <th>Type</th>
                <th>Key Source</th>
                <th className="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(row => {
                const info = sourceInfo(row.key_source)
                return (
                  <tr key={row.provider_id} className="hover:bg-base-300/50">
                    <td className="font-medium">{row.provider_name}</td>
                    <td className="font-mono text-xs text-readout">{row.provider_type}</td>
                    <td>
                      <span className="tooltip tooltip-top" data-tip={info.hint}>
                        <span className={`badge badge-sm ${info.cls}`}>
                          {info.text}
                        </span>
                      </span>
                    </td>
                    <td className="text-right whitespace-nowrap">
                      {row.key_source === 'none' && row.provider_type === 'ollama' ? (
                        <span className="text-xs text-readout">No key needed (local)</span>
                      ) : (
                        <>
                          <div className="tooltip tooltip-top" data-tip={row.has_key ? "Replace this provider's key in .env" : "Write this provider's key to .env"}>
                            <button
                              type="button"
                              onClick={() => { setEditing(row); setKeyInput(''); setShowKey(false) }}
                              className="btn btn-xs btn-outline"
                            >
                              {row.has_key ? 'Rotate' : 'Set Key'}
                            </button>
                          </div>
                          {row.key_source !== 'none' && (
                            <div className="tooltip tooltip-top" data-tip="Remove this key — the provider then has none">
                              <button
                                type="button"
                                onClick={() => handleClear(row)}
                                className="btn btn-xs btn-error btn-outline"
                              >
                                Clear
                              </button>
                            </div>
                          )}
                        </>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* THE FIRST PROVIDER — the row a key can hang on. The create payload carries
          api_key, so the add form's key field stores it in the same press. */}
      {adding && (
        <ProviderConfigModal
          provider={null}
          mode="add"
          location={location}
          loading={creating}
          onSave={handleCreate}
          onCancel={() => {
            if (!creating) setAdding(false)
          }}
        />
      )}

      {/* Set/Rotate modal */}
      {editing && (
        <div
          className="fixed inset-0 z-[999] flex items-center justify-center p-4 bg-black/50"
          role="dialog"
          onClick={() => { if (!saving) setEditing(null) }}
        >
          <div
            className="bg-base-100 rounded-box w-full max-w-[var(--dialog-width-sm)] shadow-xl"
            onClick={e => e.stopPropagation()}
          >
            <div className="p-5">
              <h3 className="text-lg font-semibold text-base-content mb-1">
                {editing.has_key ? 'Rotate' : 'Set'} API Key — {editing.provider_name}
              </h3>
              <p className="text-sm text-readout mb-4">
                Written to the project's .env (gitignored) and used on the next request.
                {editing.key_source === 'env' && ' This replaces the .env key the provider uses now.'}
              </p>
              <div className="form-control">
                <label className="label">
                  <span className="label-text font-semibold">API Key</span>
                </label>
                <div className="flex gap-2">
                  <input
                    type={showKey ? 'text' : 'password'}
                    value={keyInput}
                    onChange={e => setKeyInput(e.target.value)}
                    disabled={saving}
                    placeholder="sk-... or Bearer key"
                    className="input input-bordered input-sm flex-1 font-mono"
                  />
                  <button
                    type="button"
                    onClick={() => setShowKey(!showKey)}
                    className="btn btn-sm btn-outline"
                    tabIndex={-1}
                  >
                    {showKey ? 'Hide' : 'Show'}
                  </button>
                </div>
              </div>
              <div className="flex justify-end gap-2 mt-5">
                <button
                  type="button"
                  onClick={() => setEditing(null)}
                  disabled={saving}
                  className="btn btn-neutral btn-ghost btn-sm"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={handleSave}
                  disabled={saving}
                  className="btn btn-primary btn-sm"
                >
                  {saving ? 'Saving...' : editing.has_key ? 'Rotate Key' : 'Store Key'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
