import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'

vi.mock('@/services/readinessService', () => {
  const service = { get: vi.fn() }
  return { readinessService: service, default: service }
})

import { readinessService } from '@/services/readinessService'
import ReadinessCard from '../ReadinessCard'

// comp 127's user-visible half: the card's own comment says a read failure "must not present as
// ready — that is the lie this card exists to stop". While the service swallowed the envelope the
// catch below could never run, so a dead backend left the card on "Checking…" forever.
describe('ReadinessCard — a failed read', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('says the verdict is unknown rather than spinning on Checking…', async () => {
    vi.mocked(readinessService.get).mockRejectedValue(new Error('Readiness check failed: NETWORK_ERROR'))

    render(
      <MemoryRouter>
        <ReadinessCard />
      </MemoryRouter>,
    )

    await waitFor(() => {
      expect(screen.getByText('Readiness unknown')).toBeInTheDocument()
    })
    expect(screen.queryByText('Checking…')).not.toBeInTheDocument()
  })

  it('shows the ready verdict when the backend says so', async () => {
    vi.mocked(readinessService.get).mockResolvedValue({
      ready: true,
      remaining: 0,
      items: [],
    } as never)

    render(
      <MemoryRouter>
        <ReadinessCard />
      </MemoryRouter>,
    )

    await waitFor(() => {
      expect(screen.getByText(/Ready — a model answers/)).toBeInTheDocument()
    })
  })
})
