/**
 * PipelineConfigTab — a READ-ONLY inspector of one cognitive profile.
 *
 * The profile dropdown fills four rows with the strategies the backend will actually
 * run with. The memory row is the profile's LINKED memory profile — its name and its
 * strategy — because that is the record both chat paths read at run time
 * (`chat/router.py` and `agent_chat/router.py` both resolve `profile.memory_profile.strategy`).
 *
 * Nothing here sends, saves or applies anything: a profile is edited in the Cognitive
 * Profiles tab. The component keeps its historical name; the tab it backs is an inspector.
 */

import { useEffect, useRef, useState } from 'react'
import { cognitiveProfileService, type CognitiveProfile } from '@/services/domain/CognitiveProfileService'
import { memoryProfileService, type MemoryProfile } from '@/services/domain/MemoryProfileService'
import { frontendLoggingService } from '@/services/frontendLoggingService'
import { useSettingsStore } from '@/stores/settingsStore'

type StrategyRow = 'context_builder' | 'executor' | 'response_formatter'

const ROWS: { key: StrategyRow; label: string; icon: string }[] = [
  { key: 'context_builder', label: 'Context Builder', icon: '🔍' },
  { key: 'executor', label: 'Executor', icon: '🧠' },
  { key: 'response_formatter', label: 'Response Formatter', icon: '✍️' },
]

/** One line per strategy the registries accept; an unknown value renders as itself, bare. */
const DESCRIPTIONS: Record<string, Record<string, string>> = {
  context_builder: {
    default: 'Standard context assembly from session history',
    minimal: 'Only current message + system prompt, no history',
    augmented: 'Enhanced context with RAG and external sources',
    skill_aware: 'Injects skills from global and per-agent skill files',
  },
  executor: {
    default: 'Standard LLM call with tool execution (LiteLLM)',
    fast: 'Single-pass, low tokens, no history. Optimized for speed',
    hybrid: 'Two-pass: fast shallow then deep reasoning when needed',
    stub: 'Test stub - no real LLM call',
  },
  memory_manager: {
    default: 'In-memory sliding window (50 turns)',
    noop: 'Stateless - no memory stored or retrieved',
    kv_store: 'Persistent key-value memory across sessions',
  },
  response_formatter: {
    default: 'Pass-through response formatting',
    direct_yield: 'Return raw LLM output, no post-processing',
    structured: 'Validate and enforce JSON schema output',
  },
}

export default function PipelineConfigTab() {
  const [profiles, setProfiles] = useState<CognitiveProfile[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [memory, setMemory] = useState<MemoryProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [memoryState, setMemoryState] = useState<'idle' | 'loading' | 'ready' | 'error'>('idle')
  // Guards the memory fetch against an older response overwriting a newer selection.
  const requestSeq = useRef(0)

  useEffect(() => {
    const fetchProfiles = async () => {
      setLoading(true)
      try {
        const data = await cognitiveProfileService.list()
        setProfiles(data)
      } catch (error) {
        frontendLoggingService.error('PipelineConfigTab', 'Failed to fetch profiles', error)
      } finally {
        setLoading(false)
      }
    }
    fetchProfiles()
  }, [])

  const selectedProfile = profiles.find((p) => p.id === selectedId) ?? null

  const handleProfileSelect = async (value: string) => {
    const id = value ? parseInt(value, 10) : null
    setSelectedId(id)
    setMemory(null)
    setMemoryState('idle')

    const seq = ++requestSeq.current
    const profile = profiles.find((p) => p.id === id)
    const memoryProfileId = profile?.memory_profile_id ?? null
    if (!id || !memoryProfileId) return

    setMemoryState('loading')
    try {
      const fetched = await memoryProfileService.get(memoryProfileId)
      if (requestSeq.current !== seq) return
      setMemory(fetched)
      setMemoryState('ready')
    } catch (error) {
      if (requestSeq.current !== seq) return
      frontendLoggingService.error('PipelineConfigTab', 'Failed to read the memory profile', error)
      setMemoryState('error')
    }
  }

  const showIndicators = useSettingsStore((s) => s.settings.general.showPipelineIndicators)

  const handleToggleIndicators = () => {
    const store = useSettingsStore.getState()
    store.updateSettings({
      general: {
        ...store.settings.general,
        showPipelineIndicators: !showIndicators,
      },
    })
  }

  const strategy = (value: string | undefined) => {
    if (!value) return '—'
    return value
  }

  const describe = (key: string, value: string | undefined) =>
    (value && DESCRIPTIONS[key]?.[value]) || ''

  const memoryValue = selectedProfile
    ? selectedProfile.memory_profile_id
      ? memory?.strategy ?? (memoryState === 'error' ? 'unreadable' : '…')
      : 'default'
    : ''
  const memoryName = memory?.name ?? selectedProfile?.memory_profile_name ?? null
  const memoryDescription = selectedProfile
    ? selectedProfile.memory_profile_id
      ? memoryState === 'error'
        ? 'The linked memory profile could not be read.'
        : (memory ? describe('memory_manager', memory.strategy) : '')
      : 'No memory profile linked — the pipeline falls back to default.'
    : ''

  return (
    <div className="space-y-4">
      <div>
        <label
          className="flex items-center gap-1.5 text-sm font-medium mb-1"
          htmlFor="pipeline-inspector-profile"
        >
          <span>📋</span>
          <span>Cognitive Profile</span>
        </label>
        <select
          id="pipeline-inspector-profile"
          className="select select-bordered select-sm w-full bg-base-100"
          value={selectedId ?? ''}
          onChange={(e) => handleProfileSelect(e.target.value)}
          disabled={loading}
        >
          <option value="">— Choose a profile —</option>
          {profiles.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}{p.description ? ' — ' + p.description : ''}
            </option>
          ))}
        </select>
      </div>

      {!selectedProfile ? (
        <p className="text-sm text-readout">
          Choose a profile to see the strategies a turn with that agent runs with. Profiles are
          edited in the <strong>Cognitive Profiles</strong> tab.
        </p>
      ) : (
        <div className="space-y-3">
          {ROWS.map((row) => {
            const value = selectedProfile[row.key]
            return (
              <div key={row.key} className="border-t border-base-300 pt-3">
                <p className="text-sm font-medium">
                  <span>{row.icon}</span> <span>{row.label}</span>
                </p>
                <p className="text-sm font-mono">{strategy(value)}</p>
                {describe(row.key, value) && (
                  <p className="text-xs text-readout">{describe(row.key, value)}</p>
                )}
              </div>
            )
          })}

          <div className="border-t border-base-300 pt-3">
            <p className="text-sm font-medium">
              <span>💾</span> <span>Memory Manager</span>
            </p>
            <p className="text-sm font-mono">{memoryValue}</p>
            {memoryName && (
              <p className="text-xs">Memory profile: {memoryName}</p>
            )}
            {memoryDescription && <p className="text-xs text-readout">{memoryDescription}</p>}
          </div>
        </div>
      )}

      {/* Pipeline indicators toggle — the one control this tab keeps */}
      <div className="border-t border-base-300 pt-4">
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            type="checkbox"
            className="toggle toggle-sm toggle-primary"
            checked={showIndicators}
            onChange={handleToggleIndicators}
          />
          <div>
            <span className="text-sm font-medium">Show pipeline indicators</span>
            <p className="text-xs text-readout">Display pipeline strategy badges in response footers</p>
          </div>
        </label>
      </div>
    </div>
  )
}
