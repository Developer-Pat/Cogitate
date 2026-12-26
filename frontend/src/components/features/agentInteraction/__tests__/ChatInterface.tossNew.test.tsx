/**
 * THE TOSS ⇄ NEW SLOT: the button under Send is Toss while a session is active
 * (red, deletes the session and starts fresh). With NO active session it becomes
 * a second New button — the Toss button's own geometry, blue — and calls the
 * sidebar New button's action.
 */
import { describe, it, expect, vi } from 'vitest'
import { fireEvent, render, screen } from '@/test/test-utils'
import ChatInterface from '../ChatInterface'

const baseProps = {
  onSendMessage: vi.fn(),
  isStreaming: false,
}

describe('ChatInterface — the Toss slot becomes New when no session is active', () => {
  it('is Toss with an active session — red, calls onTossSession', () => {
    const onToss = vi.fn()
    const onNew = vi.fn()
    render(
      <ChatInterface
        {...baseProps}
        onTossSession={onToss}
        onNewSession={onNew}
        hasActiveSession
      />,
    )
    const btn = screen.getByRole('button', {
      name: 'Delete this session and start a new one with the same agent',
    })
    expect(btn.textContent).toBe('Toss')
    expect(btn.className).toContain('text-error')
    expect(btn.className).not.toContain('text-primary')
    fireEvent.click(btn)
    expect(onToss).toHaveBeenCalledTimes(1)
    expect(onNew).not.toHaveBeenCalled()
  })

  it('is New with no active session — blue, same size, calls onNewSession', () => {
    const onToss = vi.fn()
    const onNew = vi.fn()
    render(
      <ChatInterface
        {...baseProps}
        onTossSession={onToss}
        onNewSession={onNew}
        hasActiveSession={false}
      />,
    )
    const btn = screen.getByRole('button', { name: 'Create new session' })
    expect(btn.textContent).toBe('New')
    expect(btn.className).toContain('text-primary')
    expect(btn.className).not.toContain('text-error')
    const classes = btn.className.split(/\s+/)
    for (const c of ['px-2', 'py-1', 'text-xs', 'font-semibold', 'rounded-lg']) {
      expect(classes).toContain(c)
    }
    fireEvent.click(btn)
    expect(onNew).toHaveBeenCalledTimes(1)
    expect(onToss).not.toHaveBeenCalled()
  })

  it('stays Toss when the caller passes no New handler', () => {
    render(
      <ChatInterface
        {...baseProps}
        onTossSession={vi.fn()}
        hasActiveSession={false}
      />,
    )
    expect(
      screen.getByRole('button', {
        name: 'Delete this session and start a new one with the same agent',
      }),
    ).toBeTruthy()
  })

  it('is absent when the page passes no Toss handler (the Exa page)', () => {
    render(<ChatInterface {...baseProps} onNewSession={vi.fn()} hasActiveSession={false} agentId="exa" />)
    expect(screen.queryByRole('button', { name: 'Create new session' })).toBeNull()
    expect(screen.queryByRole('button', { name: /Delete this session/ })).toBeNull()
  })
})
