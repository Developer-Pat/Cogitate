/**
 * THE LAYOUT FLYOUT PAIR (2026-12-21, the user's ask): the flyout gains
 * "Toggle both panels" and a "Full screen" entry beside the single-panel toggles.
 * The page owns both panel states, so the component only renders the buttons and
 * calls what it is handed; the actions themselves are pinned in
 * useChatLayout.test.ts.
 */
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@/test/test-utils'
import ChatInterface from '../ChatInterface'

describe('ChatInterface — the layout flyout pair', () => {
  it('"Toggle both panels" calls its handler', () => {
    const onToggleBothPanels = vi.fn()
    render(
      <ChatInterface
        onSendMessage={vi.fn()}
        isStreaming={false}
        onToggleBothPanels={onToggleBothPanels}
      />,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Toggle both panels' }))
    expect(onToggleBothPanels).toHaveBeenCalledTimes(1)
  })

  it('"Full screen" calls its handler and reads "Exit full screen" while active', () => {
    const onToggleFullScreen = vi.fn()
    const { rerender } = render(
      <ChatInterface
        onSendMessage={vi.fn()}
        isStreaming={false}
        onToggleFullScreen={onToggleFullScreen}
      />,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Full screen' }))
    expect(onToggleFullScreen).toHaveBeenCalledTimes(1)

    rerender(
      <ChatInterface
        onSendMessage={vi.fn()}
        isStreaming={false}
        onToggleFullScreen={onToggleFullScreen}
        fullScreen
      />,
    )
    expect(screen.getByRole('button', { name: 'Exit full screen' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Full screen' })).toBeNull()
  })

  it('both are disabled when the host passes no handlers', () => {
    render(<ChatInterface onSendMessage={vi.fn()} isStreaming={false} />)

    expect(screen.getByRole('button', { name: 'Toggle both panels' })).toHaveProperty('disabled', true)
    expect(screen.getByRole('button', { name: 'Full screen' })).toHaveProperty('disabled', true)
  })
})
