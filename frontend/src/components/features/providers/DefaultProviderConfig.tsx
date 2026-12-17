/**
 * DefaultProviderConfig Component
 *
 * Provider and model selector for the install's default model.
 *
 * THE LIST IS FILTERED BEFORE IT IS DRAWN (2026-12-08). OpenRouter's catalogue is ~476 rows and
 * the user's words at the first genuine install were "we need a better filter … scanning 400 plus
 * models is annoying". The facets are the questions that decide whether a model can drive this
 * app at all: does it call tools (the app needs `tool_choice` and structured output for titles,
 * workflows and memory), does it cost anything, how much context, and whose family.
 *
 * THE OPTION VALUE IS THE SLUG, NOT THE LABEL. OpenRouter's `name` is a display string
 * ("Google: Gemma 4 31B (free)"); it used to be what this select wrote, so the row's
 * `default_model` held a sentence no provider can dial. `id` is the model id at every other layer
 * of this codebase, and it is what an option carries now.
 */

import React, { useState, useEffect, useMemo } from 'react';
import { apiClient } from '@/services/apiClient';
import { displayModelId, isAliasModelId } from '@/utils/modelIdentity';

interface DefaultProviderConfigProps {
  currentProviderId?: number;
  currentProviderName?: string;
  currentProviderType?: string;
  currentModel?: string;
  onProviderChange: (providerId: number, providerName: string, providerType: string) => void;
  onModelChange: (model: string) => void;
  className?: string;
}

interface ProviderInfo {
  id: number;
  name: string;
  provider_type: string;
  is_active: boolean;
  is_default: boolean;
}

interface ModelInfo {
  /** The id every other layer dials (`google/gemma-4-31b-it:free`). */
  id: string;
  name: string;
  display_name?: string;
  description?: string;
  context_length?: number | null;
  pricing_prompt?: number | null;
  pricing_completion?: number | null;
  /** The nested shape some reads answer (`{prompt, completion}`, per token). */
  pricing?: { prompt?: number | null; completion?: number | null };
  is_free?: boolean;
  function_calling?: boolean;
  supported_parameters?: string[];
  top_provider?: string | null;
}

/** Context floors, cheapest question first. `0` = no floor. */
const CONTEXT_BUCKETS: Array<{ value: number; label: string }> = [
  { value: 0, label: 'Any context' },
  { value: 32000, label: '≥ 32k tokens' },
  { value: 131072, label: '≥ 128k tokens' },
  { value: 1000000, label: '≥ 1M tokens' },
];

/** BOTH prices declared zero. An absent figure is unknown, never free. */
function modelIsFree(model: ModelInfo): boolean {
  if (typeof model.is_free === 'boolean') return model.is_free;
  const prompt = model.pricing_prompt ?? model.pricing?.prompt;
  const completion = model.pricing_completion ?? model.pricing?.completion;
  if (prompt === undefined || prompt === null || completion === undefined || completion === null) {
    return false;
  }
  return Number(prompt) === 0 && Number(completion) === 0;
}

/** `true`/`false` when the payload says so, `null` when it says nothing (never a guess). */
function modelSupportsTools(model: ModelInfo): boolean | null {
  if (Array.isArray(model.supported_parameters)) {
    return model.supported_parameters.includes('tools');
  }
  if (typeof model.function_calling === 'boolean') return model.function_calling;
  return null;
}

function modelVendor(model: ModelInfo): string {
  const slug = model.id || '';
  return slug.includes('/') ? slug.split('/')[0] : '';
}

function modelLabel(model: ModelInfo): string {
  const base = displayModelId(model.display_name || model.name || model.id);
  const markers: string[] = [];
  if (modelIsFree(model)) markers.push('free');
  if (modelSupportsTools(model) === false) markers.push('no tools');
  return markers.length ? `${base} · ${markers.join(' · ')}` : base;
}

/**
 * DefaultProviderConfig Component
 */
export const DefaultProviderConfig: React.FC<DefaultProviderConfigProps> = ({
  currentProviderId,
  currentProviderName = '',
  currentProviderType: _currentProviderType = '',
  currentModel = '',
  onProviderChange,
  onModelChange,
  className = '',
}) => {
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [loadingProviders, setLoadingProviders] = useState(false);
  const [loadingModels, setLoadingModels] = useState(false);
  const [selectedProviderId, setSelectedProviderId] = useState<number>(currentProviderId ?? 0);
  const [selectedModel, setSelectedModel] = useState<string>(currentModel);
  const [modelSearch, setModelSearch] = useState('');
  const [, setSelectedProviderName] = useState<string>(currentProviderName);

  // THE FACETS
  const [freeOnly, setFreeOnly] = useState(false);
  const [toolsOnly, setToolsOnly] = useState(false);
  const [minContext, setMinContext] = useState(0);
  const [vendor, setVendor] = useState('');

  // Load providers on mount
  useEffect(() => {
    loadProviders();
  }, []);

  // Sync internal state with props when they change
  useEffect(() => {
    setSelectedProviderId(currentProviderId ?? 0);
    setSelectedProviderName(currentProviderName);
    setSelectedModel(currentModel);
  }, [currentProviderId, currentProviderName, currentModel]);

  // THE FIRST PROVIDER IS THE DEFAULT SELECTION (2026-11-21). This component is also the way a
  // fresh install CHOSES its default, and there is no `currentProviderId` then — the selects
  // used to seed themselves with `1` and `llama3.2:latest`, guesses about a machine nobody had
  // looked at. Now an unset selection takes the install's first real provider.
  useEffect(() => {
    if (loadingProviders || providers.length === 0) return
    if (providers.some((p) => p.id === selectedProviderId)) return
    const first = providers[0]
    setSelectedProviderId(first.id)
    setSelectedProviderName(first.name)
    onProviderChange(first.id, first.name, first.provider_type)
  }, [providers, loadingProviders, selectedProviderId, onProviderChange]);

  // Load models when provider changes
  useEffect(() => {
    if (selectedProviderId) {
      loadModels(selectedProviderId);
    }
  }, [selectedProviderId]);

  /**
   * Load available providers
   */
  const loadProviders = async () => {
    setLoadingProviders(true);
    try {
      const response = await apiClient.get<unknown>('/api/v1/providers/managed');
      const data = response.data as { providers?: ProviderInfo[] } | undefined;
      if (data && data.providers) {
        setProviders(data.providers);
      }
    } catch (err) {
      console.error('[DefaultProviderConfig] Failed to load providers:', err);
    } finally {
      setLoadingProviders(false);
    }
  };

  /**
   * Load models for a specific provider
   */
  const loadModels = async (providerId: number) => {
    setLoadingModels(true);
    try {
      const response = await apiClient.get<unknown>(`/api/v1/providers/managed/${providerId}/models`);
      const data = response.data as { models?: ModelInfo[] } | undefined;
      if (data && data.models) {
        // TILDE ALIASES ARE NOT OFFERED (2026-12-17, C1): `~z-ai/glm-flash-latest` is OpenRouter's
        // "latest" alias — a moving target the vendor can re-point under a running agent. A row
        // already carrying one still shows it as the "(current)" option below.
        setModels(data.models.filter((m) => !isAliasModelId(m.id)));
      } else {
        setModels([]);
      }
    } catch (err) {
      console.error('[DefaultProviderConfig] Failed to load models:', err);
      setModels([]);
    } finally {
      setLoadingModels(false);
    }
  };

  const vendors = useMemo(() => {
    const found = new Set<string>();
    models.forEach((model) => {
      const name = modelVendor(model);
      if (name) found.add(name);
    });
    return Array.from(found).sort((a, b) => a.localeCompare(b));
  }, [models]);

  // FILTER BEFORE THE LIST IS DRAWN — 476 rows are not a choice, they are a wall.
  const visibleModels = useMemo(() => {
    const query = modelSearch.trim().toLowerCase();
    return models.filter((model) => {
      if (freeOnly && !modelIsFree(model)) return false;
      if (toolsOnly && modelSupportsTools(model) !== true) return false;
      if (minContext && (model.context_length ?? 0) < minContext) return false;
      if (vendor && modelVendor(model) !== vendor) return false;
      if (!query) return true;
      return (
        (model.id || '').toLowerCase().includes(query) ||
        (model.name || '').toLowerCase().includes(query) ||
        (model.display_name || '').toLowerCase().includes(query)
      );
    });
  }, [models, freeOnly, toolsOnly, minContext, vendor, modelSearch]);

  const filtering = freeOnly || toolsOnly || minContext > 0 || vendor !== '' || modelSearch.trim() !== '';
  const selectedHidden = !!selectedModel && !visibleModels.some((m) => m.id === selectedModel);

  /**
   * Handle provider selection
   */
  const handleProviderChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const providerId = parseInt(e.target.value);
    const provider = providers.find(p => p.id === providerId);
    
    if (provider) {
      setSelectedProviderId(providerId);
      setSelectedProviderName(provider.name);
      setSelectedModel(''); // Reset model when provider changes
      setModelSearch('');
      onProviderChange(providerId, provider.name, provider.provider_type);
    }
  };

  /**
   * Handle model selection — the SLUG is what is handed back.
   */
  const handleModelChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const model = e.target.value;
    setSelectedModel(model);
    onModelChange(model);
  };

  return (
    <div className={`space-y-4 ${className}`}>
      {/* Provider Selection */}
      <div className="form-control">
        <label className="label">
          <span className="label-text font-semibold">Provider</span>
        </label>
        <select
          className="select select-bordered w-full"
          value={selectedProviderId}
          onChange={handleProviderChange}
          disabled={loadingProviders}
        >
          {loadingProviders ? (
            <option>Loading providers...</option>
          ) : (
            providers.map((provider) => (
              <option key={provider.id} value={provider.id}>
                {provider.name}
                {provider.provider_type !== provider.name && ` (${provider.provider_type})`}
                {provider.is_default && ' • Current Default'}
              </option>
            ))
          )}
        </select>
      </div>

      {/* Model Selection — facets, then search, then the list */}
      <div className="form-control">
        <label className="label">
          <span className="label-text font-semibold">Model</span>
        </label>
        {loadingModels ? (
          <select className="select select-bordered w-full" disabled>
            <option>Loading models...</option>
          </select>
        ) : models.length === 0 ? (
          <select className="select select-bordered w-full" disabled>
            <option value={currentModel}>{currentModel || 'No models available'}</option>
          </select>
        ) : (
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
              <label
                className="label cursor-pointer gap-2 py-0 tooltip tooltip-top"
                data-tip="Only models the provider prices at zero"
              >
                <input
                  type="checkbox"
                  className="checkbox checkbox-sm"
                  checked={freeOnly}
                  onChange={(e) => setFreeOnly(e.target.checked)}
                />
                <span className="label-text">Free only</span>
              </label>

              <label
                className="label cursor-pointer gap-2 py-0 tooltip tooltip-top"
                data-tip="Only models that can call tools — the app needs this for titles, workflows and memory"
              >
                <input
                  type="checkbox"
                  className="checkbox checkbox-sm"
                  checked={toolsOnly}
                  onChange={(e) => setToolsOnly(e.target.checked)}
                />
                <span className="label-text">Tools only</span>
              </label>

              <select
                className="select select-bordered select-sm tooltip tooltip-top"
                data-tip="Smallest context window to accept"
                aria-label="Minimum context"
                value={minContext}
                onChange={(e) => setMinContext(Number(e.target.value))}
              >
                {CONTEXT_BUCKETS.map((bucket) => (
                  <option key={bucket.value} value={bucket.value}>
                    {bucket.label}
                  </option>
                ))}
              </select>

              {vendors.length > 1 && (
                <select
                  className="select select-bordered select-sm tooltip tooltip-top"
                  data-tip="Only models from one vendor"
                  aria-label="Vendor"
                  value={vendor}
                  onChange={(e) => setVendor(e.target.value)}
                >
                  <option value="">All vendors</option>
                  {vendors.map((name) => (
                    <option key={name} value={name}>
                      {name}
                    </option>
                  ))}
                </select>
              )}
            </div>

            <input
              type="text"
              value={modelSearch}
              onChange={(e) => setModelSearch(e.target.value)}
              placeholder={`Search ${models.length} models...`}
              className="input input-bordered input-sm w-full"
            />

            <select
              className="select select-bordered w-full"
              aria-label="Model"
              value={selectedModel}
              onChange={handleModelChange}
            >
              <option value="">Select a model...</option>
              {/* THE STORED VALUE MUST BE AN OPTION. An install's default can be a model its
                  provider's catalogue no longer lists (measured: `deepseek-v4-flash` against a list
                  carrying `deepseek-flash`), and a select with no matching option renders BLANK — so
                  the first Save would silently replace a working model string with whatever the
                  reader then picked. A filtered-out selection is the same hazard: keep it offered. */}
              {selectedHidden && (
                <option value={selectedModel}>{`${displayModelId(selectedModel)} (${currentModel === selectedModel ? 'current' : 'selected'})`}</option>
              )}
              {visibleModels.map((model) => (
                <option key={model.id} value={model.id}>
                  {modelLabel(model)}
                </option>
              ))}
            </select>

            <p className="text-xs text-readout" aria-live="polite">
              {filtering
                ? `${visibleModels.length} of ${models.length} models match`
                : `${models.length} models`}
              {visibleModels.length === 0 && filtering && ' — widen a filter to see any'}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
