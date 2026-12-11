/**
 * MessageBubble — a reply that IS a tool call written as text must not pass for an answer.
 *
 * Measured on `base-01` (2026-12-09): a 1B local model answered "hi bob" with four lines of
 * `{"type":"function",…}` and the bubble rendered them as the reply. The chat surface's job is to
 * say what happened; the raw text stays as the record, folded.
 *
 * What is pinned:
 *  1. the notice appears, names the model AND the provider that produced it, and says nothing ran;
 *  2. the raw text is behind a fold (a `<details>` that is not open) and rendered as text, never
 *     as markdown prose;
 *  3. an ordinary answer gets no notice — the detector must not fire on prose or on a mixed reply;
 *  4. a streaming bubble is left alone (a partial stream is not evidence of the shape).
 */
import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import MessageBubble from '../MessageBubble'
import type { ConversationMessage } from '@/types/agentInteraction'

vi.mock('@/services/ttsService', () => ({
  ttsService: {
    state: 'idle',
    activeKey: null,
    subscribe: () => () => {},
    speak: vi.fn(),
    pause: vi.fn(),
    resume: vi.fn(),
    cancel: vi.fn(),
  },
}))

vi.mock('@/stores/notificationStore', () => ({
  useNotificationStore: () => ({ addNotification: vi.fn() }),
}))

const CALL = '{"type":"function","function":{"name":"datetime","parameters":{}}}'
const CALL2 = '{"type":"function","function":{"name":"search-knowledge","parameters":{"query":"x"}}}'

const assistant = (content: string, over: Partial<ConversationMessage> = {}): ConversationMessage => ({
  id: 'm-1',
  role: 'assistant',
  content,
  timestamp: new Date('2026-12-09T17:44:25Z'),
  metadata: { model: 'llama3.2:1b', provider: 'ollama' },
  ...over,
})

const renderBubble = (message: ConversationMessage, isStreaming = false) =>
  render(
    <MessageBubble
      message={message}
      isStreaming={isStreaming}
      isLast={true}
      showPipelineIndicators={false}
      ghostBubbles={false}
      speakState="idle"
      activeKey={null}
    />,
  )

describe('a tool call written as text', () => {
  it('says what happened, naming the model and the provider', () => {
    renderBubble(assistant(`${CALL}\n${CALL2}`))
    expect(screen.getByText('Answered with a tool call in text.')).toBeTruthy()
    expect(screen.getByText('llama3.2:1b (ollama)')).toBeTruthy()
    expect(screen.getByText(/nothing ran — this is not an\s+answer/)).toBeTruthy()
  })

  it('keeps the raw text behind a CLOSED fold, as text rather than markdown', () => {
    renderBubble(assistant(`${CALL}\n${CALL2}`))
    const summary = screen.getByText(/What the model sent — 2 tool calls as text/)
    const details = summary.closest('details')
    expect(details).not.toBeNull()
    expect(details!.hasAttribute('open')).toBe(false)
    const pre = details!.querySelector('pre')
    expect(pre?.textContent).toContain('datetime')
    // …and the JSON is not ALSO rendered as the bubble's prose: no markdown paragraph carries it
    const prose = Array.from(document.querySelectorAll('.markdown-content p'))
    expect(prose.some((p) => p.textContent?.includes('"function"'))).toBe(false)
  })

  it('leaves an ordinary answer alone', () => {
    renderBubble(assistant('Hi — I am Bob. What would you like to do?'))
    expect(screen.queryByText('Answered with a tool call in text.')).toBeNull()
    expect(screen.getByText(/Hi — I am Bob/)).toBeTruthy()
  })

  it('leaves a MIXED reply alone — it carries an answer', () => {
    renderBubble(assistant(`Sure, I would call: ${CALL}`))
    expect(screen.queryByText('Answered with a tool call in text.')).toBeNull()
  })

  it('leaves a streaming bubble alone until the turn ends', () => {
    renderBubble(assistant(CALL), true)
    expect(screen.queryByText('Answered with a tool call in text.')).toBeNull()
  })

  it('does not name a model it was not told about', () => {
    renderBubble(assistant(CALL, { metadata: undefined }))
    expect(screen.getByText('Answered with a tool call in text.')).toBeTruthy()
    expect(screen.getByText(/This model/)).toBeTruthy()
  })

  it('names the model id verbatim, with the provider beside it', () => {
    renderBubble(
      assistant(CALL, { metadata: { model: 'llama3.2:1b', provider: 'ollama' } }),
    )
    expect(screen.getAllByText('llama3.2:1b (ollama)').length).toBeGreaterThan(0)
  })

  it('keeps the provider when the id itself contains a slash', () => {
    // An OpenRouter id carries the vendor namespace; it is not a provider prefix.
    renderBubble(
      assistant(CALL, { metadata: { model: 'inclusionai/ling-3.0-flash', provider: 'openrouter' } }),
    )
    expect(screen.getAllByText('inclusionai/ling-3.0-flash (openrouter)').length).toBeGreaterThan(0)
  })
})
