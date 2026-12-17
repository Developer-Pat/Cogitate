/**
 * A model's IDENTITY is the PAIR (provider, model id), never the id alone.
 *
 * A curated row's unique key is `(provider_id, model_id)`: the same model id is offered by more
 * than one provider (`openai/gpt-oss-120b` sits under openrouter and groq), so an option that
 * carries only the id cannot tell two providers' rows apart — and a select bound to the id alone
 * silently keeps its selection when the provider control beside it changes.
 *
 * A picker option's VALUE therefore carries the pair:
 *
 *     <encodeURIComponent(provider)>|<model_id>
 *
 * The provider side is percent-encoded so a provider name can never contain the separator (nor be
 * confused with it), and parsing splits at the FIRST `|`, so the model id may contain anything —
 * `/`, `:`, `|`, `~` included.
 */

/**
 * A provider's "latest" ALIAS id starts with a tilde (`~moonshotai/kimi-latest` — OpenRouter's
 * spelling). An alias is a moving target: the vendor moves it under an agent that pinned it, so
 * the model pickers do not OFFER aliases as a choice. A row already bound to one keeps it (the
 * pickers show it as the "current" option), and no picker ever rewrites the stored id.
 */
export function isAliasModelId(modelId: string | null | undefined): boolean {
  return (modelId || '').trim().startsWith('~')
}

/** A model id as a reader should see it — the alias tilde is routing, not identity. */
export function displayModelId(modelId: string | null | undefined): string {
  return (modelId || '').trim().replace(/^~/, '')
}

const SEPARATOR = '|'

/** The option value for a (provider, model id) pair. */
export function modelIdentityValue(provider: string, modelId: string): string {
  return `${encodeURIComponent(provider)}${SEPARATOR}${modelId}`
}

/** The two halves of a model's identity. */
export interface ModelIdentity {
  provider: string
  modelId: string
}

/**
 * Parse an option value back into its pair. `null` when the value carries no pair — the empty
 * placeholder option (`''`) and any bare slug are not identities.
 */
export function parseModelIdentityValue(value: string): ModelIdentity | null {
  const at = value.indexOf(SEPARATOR)
  if (at <= 0) return null
  try {
    return {
      provider: decodeURIComponent(value.slice(0, at)),
      modelId: value.slice(at + 1),
    }
  } catch {
    return null
  }
}
