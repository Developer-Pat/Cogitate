/**
 * comp 11 / D7 — the attach button renders wherever the composer does.
 *
 * It was inside `{!!sessionId && …}`, and the agent chat passes no session id — so the one page that
 * sends attachments never showed the paperclip. The gate guarded nothing: files stage in the
 * composer's own state and the upload resolves the ACTIVE session at send time.
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@/test/test-utils'
import ChatInterface from '../ChatInterface'

describe('ChatInterface — the attach control', () => {
  it('renders the paperclip without a sessionId prop', () => {
    render(<ChatInterface onSendMessage={vi.fn()} isStreaming={false} />)

    expect(screen.getByRole('button', { name: 'Attach file' })).toBeTruthy()
  })

  it('renders it on the Exa chat too, which passes no session either', () => {
    render(<ChatInterface onSendMessage={vi.fn()} isStreaming={false} agentId="exa" exaConnected />)

    expect(screen.getByRole('button', { name: 'Attach file' })).toBeTruthy()
  })
})
