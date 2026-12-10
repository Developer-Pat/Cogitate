/**
 * A reply that IS a tool call, written as TEXT.
 *
 * Measured on `base-01` (2026-12-09, a 1B local model): asked "hi bob", the model answered with
 * four lines of
 *
 *     {"type":"function","function":{"name":"datetime","parameters":{}}}
 *     {"type":"function","function":{"name":"search-knowledge",…}}
 *
 * — the tool contract echoed as prose instead of a call, and the app rendered it as the answer.
 *
 * THE RULE: this module only REPORTS what the model wrote. It never executes and never rewrites:
 * a call the model could not make has no arguments anyone validated, and turning prose into an
 * execution would be the app acting on a sentence. The bubble says what happened and keeps the
 * raw text as the record.
 *
 * ALL-OR-NOTHING: the reply counts only when EVERYTHING in it parses as function-call JSON. A
 * model that writes "Sure — {"type":"function",…}" has produced an answer with an example in it,
 * and collapsing that would hide the answer.
 */

export interface ToolCallText {
  /** The names the model wrote, in order. Reported, never executed. */
  names: string[]
}

type JsonObject = Record<string, unknown>

function functionName(value: unknown): string | null {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null
  const obj = value as JsonObject
  const fn = obj.function
  if (fn && typeof fn === 'object' && !Array.isArray(fn)) {
    const name = (fn as JsonObject).name
    if (typeof name === 'string' && name.trim()) return name.trim()
  }
  // The other shape models copy: {"type":"function","name":"…","arguments":{…}}
  if (obj.type === 'function' && typeof obj.name === 'string' && obj.name.trim()) {
    return obj.name.trim()
  }
  return null
}

/** Split a run of concatenated JSON objects; `null` when anything in it is not one. */
function splitJsonObjects(text: string): JsonObject[] | null {
  const out: JsonObject[] = []
  let i = 0
  while (i < text.length) {
    while (i < text.length && /\s/.test(text[i])) i += 1
    if (i >= text.length) break
    if (text[i] !== '{') return null

    let depth = 0
    let inString = false
    let escaped = false
    let j = i
    for (; j < text.length; j += 1) {
      const ch = text[j]
      if (inString) {
        if (escaped) escaped = false
        else if (ch === '\\') escaped = true
        else if (ch === '"') inString = false
      } else if (ch === '"') {
        inString = true
      } else if (ch === '{') {
        depth += 1
      } else if (ch === '}') {
        depth -= 1
        if (depth === 0) {
          j += 1
          break
        }
        if (depth < 0) return null
      }
    }
    if (depth !== 0) return null

    try {
      const parsed: unknown = JSON.parse(text.slice(i, j))
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return null
      out.push(parsed as JsonObject)
    } catch {
      return null
    }
    i = j
  }
  return out.length ? out : null
}

/**
 * The tool calls a reply is made of, or `null` when the reply is not that shape.
 */
export function readToolCallText(content: string | null | undefined): ToolCallText | null {
  const text = String(content ?? '').trim()
  if (!text || text[0] !== '{') return null

  // First the honest question: does the whole thing PARSE as function-call objects?
  const values = splitJsonObjects(text)
  if (values) {
    const names: string[] = []
    for (const value of values) {
      const name = functionName(value)
      if (!name) return null // one non-call object makes this a mixed reply, not the defect
      names.push(name)
    }
    return { names }
  }

  // It does not — and that is itself the measured shape: a weak model's braces are unreliable
  // (base-01 wrote `…"parameters":{"}}}` and closed a later object one brace short). So the
  // fallback asks the SHAPE question, line by line, refusing anything that is not wholly a call.
  return readBrokenCallLines(text)
}

/**
 * The SHAPE fallback: every non-empty line is a function-call opening, with a name.
 *
 * Anchored at the start of the line, so prose carrying an example is refused. A line that is not
 * a call opening (or the OpenAI `{"name":…,"arguments":…}` form) refuses the whole reply.
 */
function readBrokenCallLines(text: string): ToolCallText | null {
  const lines = text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
  if (lines.length === 0) return null

  const names: string[] = []
  for (const line of lines) {
    const isCall = CALL_LINE.test(line)
    const isOpenAIShape = OPENAI_LINE.test(line) && /"arguments"\s*:/.test(line)
    if (!isCall && !isOpenAIShape) return null
    const name = NAME_PATTERN.exec(line)
    if (!name) return null
    names.push(name[1].trim())
  }
  return { names }
}

const CALL_LINE = /^\{\s*"type"\s*:\s*"function"/
const OPENAI_LINE = /^\{\s*"name"\s*:\s*"/
const NAME_PATTERN = /"name"\s*:\s*"([^"]+)"/
