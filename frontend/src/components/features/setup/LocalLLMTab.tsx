/**
 * LocalLLMTab — the first-run local door, as a RESULT rather than instructions.
 *
 * What this replaces: the tab used to print `curl … | sh` and stop. A stranger with a server
 * already running had to leave Setup, find the Provider Dashboard, add a row by hand and pick a
 * model from a list the app had not shown them.
 *
 * The build is the design's (`local/first-run-door/design.md` §4b/§4c/§4f):
 *  - the tab READS what answers — `GET /providers/local/discover` dials this machine's local
 *    defaults row-or-no-row, so a fresh install learns something here;
 *  - the honest fourth state is rendered as itself: a server that answers with an EMPTY catalogue
 *    is "running, nothing pulled yet", not a failure;
 *  - a server already configured at that address is NAMED, and adopting chooses its model rather
 *    than offering a duplicate row;
 *  - the typed address is the LAN half: a model on the desktop with the app on a laptop is the
 *    ordinary home-lab shape, and a loopback poll cannot see it;
 *  - the adopt press writes through the one path and re-reads the verdict, so the tab says what
 *    changed instead of guessing.
 *
 * The two facts in the copy are separate facts on purpose (design §3): a local model answers chat;
 * the tool-using paths need a model that can hold a tool contract; and Exa is unaffected because it
 * runs as an EXTERNAL agent over ACP on its own model. The copy names the protocol, never a
 * runtime — Exa's agent is configurable, and Hermes is only today's default.
 */

import { useCallback, useEffect, useState } from 'react'
import ProviderConfigModal from '@/components/features/providers/ProviderConfigModal'
import PortalTooltip from '@/components/ui/PortalTooltip'
import { useProviderConfig } from '@/hooks/useProviderConfig'
import { useNotificationStore } from '@/stores/notificationStore'
import { frontendLoggingService } from '@/services/frontendLoggingService'
import {
  adoptLocalModel,
  discoverLocal,
  localRowName,
  providerTypeLabel,
  type AdoptResult,
  type LocalCandidate,
  type LocalDiscovery,
} from '@/services/domains/providers/discoveryService'
import type { ProviderConfigCreate, ProviderConfigUpdate } from '@/types/providers'

interface LocalLLMTabProps {
  /** Called after a successful adopt so the host page can re-read the readiness verdict. */
  onApplied?: (ready: boolean) => void
}

const candidateKey = (c: LocalCandidate) => `${c.provider_type}:${c.base_url}`

export default function LocalLLMTab({ onApplied }: LocalLLMTabProps) {
  const [discovery, setDiscovery] = useState<LocalDiscovery | null>(null)
  const [loading, setLoading] = useState(true)
  const [failed, setFailed] = useState<string | null>(null)

  // The model chosen per candidate — a server's list varies, so one shared value would not hold.
  const [chosen, setChosen] = useState<Record<string, string>>({})
  const [adoptingKey, setAdoptingKey] = useState<string | null>(null)
  const [applied, setApplied] = useState<AdoptResult | null>(null)
  const [adoptFailed, setAdoptFailed] = useState<string | null>(null)

  // The LAN half — typed because nothing on this machine can dial it.
  const [typedType, setTypedType] = useState<'ollama' | 'llama'>('ollama')
  const [typedAddress, setTypedAddress] = useState('')
  const [typedFailure, setTypedFailure] = useState<string | null>(null)

  // The escape hatch (§4f): the form the adopt press cannot cover (a key, a priority, a name).
  const [handAdd, setHandAdd] = useState(false)
  const { createProvider, loading: savingProvider } = useProviderConfig()

  const read = useCallback(async (target?: { base_url: string; provider_type: string }) => {
    setLoading(true)
    setFailed(null)
    try {
      const data = await discoverLocal(target)
      setDiscovery(data)
      // A fresh read invalidates no choice: the models may differ, so keep only what still exists.
      setChosen((current) => {
        const next: Record<string, string> = {}
        for (const candidate of data.candidates) {
          const picked = current[candidateKey(candidate)]
          if (picked && candidate.models.includes(picked)) next[candidateKey(candidate)] = picked
        }
        return next
      })
    } catch (err) {
      frontendLoggingService.error('LocalLLMTab', 'Local discovery failed', err)
      setFailed(
        err instanceof Error
          ? err.message
          : 'The probe did not answer — nothing here is a verdict about this machine.',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void read()
  }, [read])

  const checkTypedAddress = async () => {
    const address = typedAddress.trim()
    setTypedFailure(null)
    if (!address) {
      setTypedFailure('Enter the address first — e.g. http://192.168.0.10:11434')
      return
    }
    if (!/^https?:\/\//.test(address)) {
      setTypedFailure('The address must start with http:// or https://')
      return
    }
    await read({ base_url: address, provider_type: typedType })
  }

  const adopt = async (candidate: LocalCandidate) => {
    const key = candidateKey(candidate)
    const model = chosen[key] || candidate.models[0]
    if (!model) return
    setAdoptingKey(key)
    setAdoptFailed(null)
    setApplied(null)
    try {
      const result = await adoptLocalModel({
        provider_type: candidate.provider_type,
        base_url: candidate.base_url,
        model,
      })
      setApplied(result)
      useNotificationStore
        .getState()
        .addSuccess(
          'Model set',
          result.readiness?.ready
            ? `${providerTypeLabel(candidate.provider_type)} (${model}) is answering this install`
            : `${providerTypeLabel(candidate.provider_type)} (${model}) is set — the readiness items say the rest`,
        )
      await read()
      onApplied?.(Boolean(result.readiness?.ready))
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Could not adopt this model'
      setAdoptFailed(message)
      useNotificationStore.getState().addError('Local model not adopted', message)
      frontendLoggingService.error('LocalLLMTab', 'Adopt failed', err)
    } finally {
      setAdoptingKey(null)
    }
  }

  const saveHandAdd = async (config: ProviderConfigCreate | ProviderConfigUpdate) => {
    // A write that refuses must SAY so: the form stays open with the server's reason (a name
    // already in use is the common one) rather than closing over a row that was never made.
    try {
      await createProvider(config as ProviderConfigCreate)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'The provider could not be added'
      useNotificationStore.getState().addError('Provider not added', message)
      frontendLoggingService.error('LocalLLMTab', 'Hand-added provider failed', err)
      return
    }
    setHandAdd(false)
    await read()
    onApplied?.(false)
  }

  const candidates = discovery?.candidates ?? []
  const answered = candidates.filter((c) => c.state === 'healthy')
  const firstAnswer = answered[0] ?? candidates[0]

  return (
    <div className="space-y-4">
      {/* The RESULT: what answers on this machine, server by server. */}
      <div className="bg-base-200 rounded-lg border border-base-300 p-5 space-y-4">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="font-semibold text-base-content">Local LLM</h3>
            <p className="text-sm text-readout mt-1">
              A model server on this machine can answer chat instead of a cloud key. Nothing needs
              it — if you have a key, the Express tab is shorter.
            </p>
          </div>
          {/* The tips on the card's right edge are PORTALLED: a DaisyUI bubble centred under a
              short button here overhangs the card's right edge and puts a sideways scrollbar on
              the panels below (measured 975 client / 1066 scroll before the swap). */}
          <PortalTooltip content="Ask the local servers again" side="bottom" className="shrink-0">
            <button
              type="button"
              onClick={() => void read()}
              disabled={loading}
              className="btn btn-sm btn-ghost rounded-[var(--button-radius)]"
            >
              {loading ? 'Checking…' : 'Check again'}
            </button>
          </PortalTooltip>
        </div>

        {failed && (
          <p className="text-sm text-warning">
            {failed} Nothing here is a verdict about this machine — check the server and press
            Check again.
          </p>
        )}

        {!failed && loading && !discovery && (
          <p className="text-sm text-readout">Asking the local servers…</p>
        )}

        {!failed && discovery && answered.length === 0 && (
          <div className="space-y-2">
            <p className="text-sm font-medium text-base-content">
              Nothing answered on this machine.
            </p>
            <p className="text-sm text-readout">
              Start a server and press Check again — Ollama listens on{' '}
              <code className="font-mono text-xs bg-base-300 px-1 rounded">localhost:11434</code>;
              llama.cpp on{' '}
              <code className="font-mono text-xs bg-base-300 px-1 rounded">127.0.0.1:8080/v1</code>
              .
            </p>
            <ul className="text-sm text-readout list-disc list-inside space-y-1">
              <li>
                Install Ollama:{' '}
                <code className="font-mono text-xs bg-base-300 px-1 rounded">
                  curl -fsSL https://ollama.com/install.sh | sh
                </code>
              </li>
              <li>
                Start it:{' '}
                <code className="font-mono text-xs bg-base-300 px-1 rounded">ollama serve</code>
              </li>
              <li>
                Pull a model:{' '}
                <code className="font-mono text-xs bg-base-300 px-1 rounded">
                  ollama pull llama3.2
                </code>
              </li>
            </ul>
          </div>
        )}

        {!failed && discovery && candidates.length > 0 && (
          <div className="space-y-3">
            {candidates.map((candidate) => {
              const key = candidateKey(candidate)
              const label = providerTypeLabel(candidate.provider_type)
              const up = candidate.state === 'healthy'
              const model = chosen[key] || candidate.models[0] || ''
              return (
                <div
                  key={key}
                  className="bg-base-100 rounded-lg px-4 py-3 border border-base-content/10 space-y-2"
                >
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <div className="min-w-0">
                      <span className="font-medium text-sm text-base-content">{label}</span>
                      <span className="text-xs text-readout ml-2 font-mono">{candidate.base_url}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      {candidate.source === 'typed' && (
                        <PortalTooltip content="You typed this address" side="top" className="shrink-0">
                          <span className="badge badge-ghost badge-sm">you typed this</span>
                        </PortalTooltip>
                      )}
                      {up ? (
                        <span className="badge badge-success badge-outline badge-sm">Answered</span>
                      ) : (
                        <PortalTooltip content="Nothing is listening here" side="top" className="shrink-0">
                          <span className="badge badge-ghost badge-outline badge-sm">No answer</span>
                        </PortalTooltip>
                      )}
                    </div>
                  </div>

                  {up && candidate.configured_as && (
                    <p className="text-xs text-success">
                      Already configured as “{candidate.configured_as}” — choosing a model here
                      changes which model that provider serves.
                    </p>
                  )}

                  {up && candidate.models.length === 0 && (
                    <p className="text-sm text-readout">
                      The server is running, but it lists no models yet. Pull one first — for
                      Ollama: <code className="font-mono text-xs bg-base-300 px-1 rounded">ollama pull llama3.2</code> — then press Check again.
                    </p>
                  )}

                  {up && candidate.models.length > 0 && (
                    <div className="flex flex-wrap items-end gap-2">
                      <div className="min-w-0 flex-1">
                        <label
                          className="block text-xs font-medium text-label mb-1"
                          htmlFor={`local-model-${key}`}
                        >
                          Model the server lists
                        </label>
                        <select
                          id={`local-model-${key}`}
                          value={model}
                          onChange={(e) => setChosen({ ...chosen, [key]: e.target.value })}
                          disabled={adoptingKey !== null}
                          data-tip="A model this server says it can run"
                          className="tooltip tooltip-bottom select select-bordered select-sm w-full"
                        >
                          {candidate.models.map((name) => (
                            <option key={name} value={name}>
                              {name}
                            </option>
                          ))}
                        </select>
                      </div>
                      <PortalTooltip content="Make this model the install’s model" side="top" className="shrink-0">
                        <button
                          type="button"
                          onClick={() => void adopt(candidate)}
                          disabled={adoptingKey !== null || !model}
                          className="btn btn-primary btn-sm rounded-[var(--button-radius)]"
                        >
                          {adoptingKey === key ? (
                            <>
                              <span className="loading loading-spinner loading-xs" /> Setting it…
                            </>
                          ) : (
                            'Use this model'
                          )}
                        </button>
                      </PortalTooltip>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}

        {adoptFailed && (
          <div className="p-2 bg-error/10 border border-error/20 rounded text-xs text-error">
            {adoptFailed}
          </div>
        )}

        {applied && (
          <div className="p-3 bg-success/10 border border-success/30 rounded text-sm space-y-1">
            <p className="font-medium text-success">
              {applied.readiness?.ready
                ? 'This install is ready.'
                : 'Applied — the readiness items below say the rest.'}
            </p>
            <ul className="text-xs text-readout list-disc list-inside">
              {applied.log.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* The LAN half — the door a loopback poll cannot open. */}
      <div className="bg-base-200 rounded-lg border border-base-300 p-5 space-y-3">
        <div>
          <h3 className="font-semibold text-base-content">A server on another machine</h3>
          <p className="text-sm text-readout mt-1">
            A model on the desktop and the app on a laptop is the ordinary home-lab shape. Type the
            address here — it is dialled once, and what it serves is shown before anything is
            written.
          </p>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <div>
            <label className="block text-xs font-medium text-label mb-1" htmlFor="local-typed-type">
              Server kind
            </label>
            <select
              id="local-typed-type"
              value={typedType}
              onChange={(e) => setTypedType(e.target.value === 'llama' ? 'llama' : 'ollama')}
              disabled={loading}
              data-tip="The kind of server at that address"
              className="tooltip tooltip-bottom select select-bordered select-sm"
            >
              <option value="ollama">Ollama</option>
              <option value="llama">llama.cpp</option>
            </select>
          </div>
          <div className="min-w-0 flex-1">
            <label className="block text-xs font-medium text-label mb-1" htmlFor="local-typed-address">
              Address
            </label>
            <input
              id="local-typed-address"
              type="text"
              value={typedAddress}
              onChange={(e) => setTypedAddress(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') void checkTypedAddress()
              }}
              disabled={loading}
              placeholder="http://192.168.0.10:11434"
              spellCheck={false}
              data-tip="Include http:// and the port"
              className="tooltip tooltip-bottom input input-bordered input-sm w-full font-mono"
            />
          </div>
          <PortalTooltip content="Dial it and show what it serves" side="top" className="shrink-0">
            <button
              type="button"
              onClick={() => void checkTypedAddress()}
              disabled={loading}
              className="btn btn-sm btn-outline rounded-[var(--button-radius)]"
            >
              Check this address
            </button>
          </PortalTooltip>
        </div>
        {typedFailure && <p className="text-sm text-warning">{typedFailure}</p>}
      </div>

      {/* What a local model can and cannot do — two separate facts (design §3). */}
      <div className="bg-base-200 rounded-lg border border-base-300 p-5 space-y-2">
        <h3 className="font-semibold text-base-content">What a local model does and does not do</h3>
        <p className="text-sm text-readout">
          <span className="text-base-content">A local model answers chat.</span> The tool-using
          parts — agents, workflows — need a model that can hold a tool contract, which is why the
          Express tab’s picks are marked <span className="text-base-content">strong</span>: somebody
          drove them end to end. A <span className="text-base-content">grab bag</span> local model
          is one nobody has driven.
        </p>
        <p className="text-sm text-readout">
          <span className="text-base-content">Exa is unaffected.</span> It runs as an external
          agent over ACP, on its own model — this setting does not change it.
        </p>
        <div className="pt-1">
          <button
            type="button"
            onClick={() => setHandAdd(true)}
            data-tip="Set the name, address and priority yourself"
            className="tooltip tooltip-top link link-primary text-sm"
          >
            Add a local provider by hand
          </button>
        </div>
      </div>

      {handAdd && (
        <ProviderConfigModal
          provider={null}
          mode="add"
          location="local"
          onSave={saveHandAdd}
          onCancel={() => setHandAdd(false)}
          loading={savingProvider}
          initial={{
            provider_type: firstAnswer?.provider_type ?? typedType,
            base_url: firstAnswer?.base_url ?? typedAddress.trim(),
            name: localRowName(
              firstAnswer?.provider_type ?? typedType,
              firstAnswer?.base_url ?? typedAddress.trim(),
              firstAnswer?.configured_as ?? null,
            ),
          }}
        />
      )}
    </div>
  )
}
