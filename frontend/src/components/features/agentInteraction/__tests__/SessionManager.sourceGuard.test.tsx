/**
 * SessionManager — the source guard (the Exa leak, session 88).
 *
 * The agent chat's session panel must never show an Exa row. The guard hides a row
 * ONLY on a positive signal (`source === 'exa'`) — never on an absent field, because
 * some loader paths drop fields and hiding on absence swallowed real agent sessions.
 * That is why the real fix for the leak is the tag surviving the mapping (tested in
 * SessionsService.test.ts); these tests pin the guard itself so a tidy-up cannot
 * weaken it back to an absence heuristic or drop it.
 */
import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import SessionManager from '../SessionManager'
import type { ConversationSession } from '@/types/agentInteraction'

vi.mock('@/stores/notificationStore', () => ({
  useNotificationStore: (selector: (s: unknown) => unknown) =>
    selector({ addNotification: vi.fn() }),
}))

const session = (over: Partial<ConversationSession>): ConversationSession => ({
  id: '1',
  title: 'Session',
  agentId: '19',
  messages: [],
  createdAt: new Date(),
  updatedAt: new Date(),
  isActive: false,
  ...over,
})

const renderPanel = (sessions: ConversationSession[]) =>
  render(
    <SessionManager
      sessions={sessions}
      currentSession={null}
      onSessionSelect={async () => {}}
      onSessionDelete={() => {}}
    />
  )

describe('SessionManager — the source guard', () => {
  it('agent variant hides a row tagged source=exa and keeps the agent row', () => {
    renderPanel([
      session({ id: '1', title: 'Agent Chat', source: 'agent' }),
      session({ id: '2', title: 'Exa Chat', agentId: '', source: 'exa' }),
    ])
    expect(screen.getByText('Agent Chat')).toBeTruthy()
    expect(screen.queryByText('Exa Chat')).toBeNull()
  })

  it('agent variant keeps an untagged row — absence is never an Exa signal', () => {
    renderPanel([session({ id: '3', title: 'Legacy Session' })])
    expect(screen.getByText('Legacy Session')).toBeTruthy()
  })
})
