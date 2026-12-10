/**
 * `readToolCallText` — the reply that is a tool call written as text.
 *
 * Measured shape (base-01, 2026-12-09, llama3.2:1b): four lines of
 * `{"type":"function","function":{"name":…,"parameters":…}}` as the whole answer.
 *
 * What these pin:
 *  - that shape (one object, and several concatenated) is recognised, with the names reported;
 *  - a MIXED reply ("Sure — {…}") is NOT: it carries an answer, and collapsing it would hide it;
 *  - malformed or truncated JSON is not a call (a stream cut mid-object must not be reclassified);
 *  - prose, an empty reply and an unrelated JSON object are not calls;
 *  - it never throws, on any input.
 */
import { describe, it, expect } from 'vitest'
import { readToolCallText } from '../toolCallText'

const CALL = '{"type":"function","function":{"name":"datetime","parameters":{}}}'
const CALL2 = '{"type":"function","function":{"name":"search-knowledge","parameters":{"query":"x"}}}'
const OPENAI_SHAPE = '{"type":"function","name":"update-state","arguments":{"key":"k"}}'

// THE MEASURED REPLY (base-01, 2026-12-09, llama3.2:1b): verbatim, broken braces and all — the
// first object never closes its `parameters` string and the last is one brace short. A strict
// parser refuses it; the shape check must not, or the defect that started this work goes silent.
const MEASURED = [
  '{"type":"function","function":{"name":"datetime","parameters":{"}}}',
  '{"type":"function","function":{"name":"search-knowledge","parameters":{"query": "how does the trigger service work?"}}}',
  '{"type":"function","function":{"name":"update-state","parameters":{"key": "location", "value": "Omaha, Nebraska"}}}',
  '{"type":"function","function":{"name":"update-beat","parameters":{"list": "[\'middle-east-vox\', \'south-asia-vox\']", "action": "add", "beat": "middle-east-vox"}}',
].join('\n')

describe('readToolCallText', () => {
  it('recognises one call and reports its name', () => {
    expect(readToolCallText(CALL)).toEqual({ names: ['datetime'] })
  })

  it('recognises several concatenated calls, in order', () => {
    expect(readToolCallText(`${CALL}\n${CALL2}\n${OPENAI_SHAPE}`)).toEqual({
      names: ['datetime', 'search-knowledge', 'update-state'],
    })
  })

  it('tolerates blank lines and indentation between calls', () => {
    expect(readToolCallText(`\n  ${CALL}\n\n  ${CALL2}\n`)).toEqual({
      names: ['datetime', 'search-knowledge'],
    })
  })

  it('refuses a MIXED reply — prose with an example in it is an answer', () => {
    expect(readToolCallText(`Sure, I would call: ${CALL}`)).toBeNull()
    expect(readToolCallText(`${CALL}\nHope that helps!`)).toBeNull()
  })

  it('refuses truncated JSON — a stream cut mid-object is not a call', () => {
    expect(readToolCallText('{"type":"function","function":{"name":"datet')).toBeNull()
  })

  it('recognises the MEASURED reply, whose braces are broken on two of four lines', () => {
    expect(readToolCallText(MEASURED)).toEqual({
      names: ['datetime', 'search-knowledge', 'update-state', 'update-beat'],
    })
  })

  it('recognises a single call whose braces never close', () => {
    expect(readToolCallText('{"type":"function","function":{"name":"datetime","parameters":{"}}}')).toEqual({
      names: ['datetime'],
    })
  })

  it('refuses an unrelated JSON object', () => {
    expect(readToolCallText('{"answer":"hello"}')).toBeNull()
    expect(readToolCallText('{"type":"function"}')).toBeNull()
  })

  it('refuses ordinary prose, an empty reply, and nothing at all', () => {
    expect(readToolCallText('hi bob')).toBeNull()
    expect(readToolCallText('')).toBeNull()
    expect(readToolCallText(null)).toBeNull()
    expect(readToolCallText(undefined)).toBeNull()
  })

  it('keeps a string value containing a brace intact (no naive split)', () => {
    const tricky = '{"type":"function","function":{"name":"search","parameters":{"q":"a } brace"}}}'
    expect(readToolCallText(tricky)).toEqual({ names: ['search'] })
  })
})
