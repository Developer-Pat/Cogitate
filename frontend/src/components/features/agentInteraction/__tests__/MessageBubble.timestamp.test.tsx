/**
 * MessageBubble — the timestamp shows the DATE only when it is not today.
 *
 * WHY THIS EXISTS
 * A transcript printed time-of-day alone, so an answer from a previous session —
 * two days old — read as this afternoon. It was nearly filed as a live agent
 * answering from stale context. The session list carries the day; the transcript
 * did not.
 *
 * The rule this pins: today's rows stay exactly as they were (time only, the
 * narrow case), and any other day gains its date, with the YEAR only when the
 * message is from a different year. Both roles go through one formatter, so the
 * user's rows and the assistant's rows are asserted separately rather than
 * assumed.
 *
 * The clock is FROZEN: a test that reads the real one is correct only on the day
 * it was written.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import ResponseStream from '../ResponseStream'

vi.mock('@/services/ttsService', () => ({
  ttsService: {
    get state() { return 'idle' },
    get activeKey() { return null },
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

// Local-time constructors on purpose: the formatter reads the user's local day,
// so a UTC literal would make the assertion depend on the runner's timezone.
const NOW = new Date(2026, 11, 11, 20, 0, 0)     // Fri 11 Dec 2026, 20:00 local

const message = (role: 'user' | 'assistant', when: Date, text: string) => ({
  id: `${role}-${when.getTime()}`,
  role,
  content: text,
  timestamp: when,
})

const timeText = (text: string) => screen.getByText(text).closest('.chat')
  ?.querySelector('time')?.textContent ?? ''

describe('the transcript timestamp', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(NOW)
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('leaves TODAY time-only, for the user and the assistant alike', () => {
    render(
      <ResponseStream
        messages={[
          message('user', new Date(2026, 11, 11, 9, 5, 0), 'Morning question.'),
          message('assistant', new Date(2026, 11, 11, 9, 6, 0), 'Morning answer.'),
        ]}
        isStreaming={false}
      />
    )

    for (const text of ['Morning question.', 'Morning answer.']) {
      const shown = timeText(text)
      expect(shown).toMatch(/^\d{2}:\d{2}:\d{2}\s(AM|PM)$/)
      expect(shown).not.toContain('Dec')   // no date noise on today's rows
    }
  })

  it('adds the day for a message from an earlier day — the stale-answer case', () => {
    render(
      <ResponseStream
        messages={[
          message('user', new Date(2026, 2, 5, 14, 47, 0), 'Question from March.'),
          message('assistant', new Date(2026, 2, 5, 14, 48, 0), 'Answer from March.'),
        ]}
        isStreaming={false}
      />
    )

    for (const [text, clock] of [
      ['Question from March.', '02:47'],
      ['Answer from March.', '02:48'],
    ] as const) {
      const shown = timeText(text)
      expect(shown).toContain('Mar 5')
      expect(shown).toContain(clock)     // the time is kept, not replaced
    }
  })

  it('adds the year only when the message is from a different year', () => {
    render(
      <ResponseStream
        messages={[
          message('assistant', new Date(2026, 11, 10, 23, 59, 0), 'Yesterday.'),
          message('assistant', new Date(2025, 11, 11, 16, 30, 0), 'Last year.'),
        ]}
        isStreaming={false}
      />
    )

    const yesterday = timeText('Yesterday.')
    expect(yesterday).toContain('Dec 10')
    expect(yesterday).not.toContain('2026')   // same year — the year is noise

    const lastYear = timeText('Last year.')
    expect(lastYear).toContain('Dec 11, 2025')
  })
})
