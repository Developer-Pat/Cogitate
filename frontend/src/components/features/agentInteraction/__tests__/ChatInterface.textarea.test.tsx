/**
 * THE FIRST-LETTER CLIP (2026-12-21): the chat textarea carried `p-0` inside the
 * wrapper's `px-3`, so the textarea's own clip edge sat at the text origin and the
 * first glyph's left stem was cut — an `h` read as an `n`. A horizontal padding
 * INSIDE the textarea moves the text origin off the clip edge; the wrapper's
 * padding is outside the textarea and does not help.
 */
import { describe, it, expect, vi } from 'vitest'
import { render } from '@/test/test-utils'
import ChatInterface from '../ChatInterface'

describe('ChatInterface — the message textarea keeps its text off the clip edge', () => {
  it('gives the textarea horizontal padding (not p-0)', () => {
    const { container } = render(<ChatInterface onSendMessage={vi.fn()} isStreaming={false} />)
    const textarea = container.querySelector('textarea')!
    const classes = textarea.className.split(/\s+/)
    expect(classes).not.toContain('p-0')
    expect(classes.some((c) => ['px-1', 'px-2', 'px-3', 'pl-1', 'pl-2', 'pl-3'].includes(c))).toBe(true)
  })
})
