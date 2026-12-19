// G4 — the Stop copy names whoever can start the app again.
//
// Under `cogitate.service` the next start is `sudo systemctl start cogitate`; under the dev
// launcher it is `./cogitate.sh start`. The card reads which from `/system/status`'s
// `managed_by` (the backend answers from systemd's own INVOCATION_ID marker). A failed read
// or any other value keeps the launcher wording the card always had.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

vi.mock('@/services/domains/system/lifecycleService', () => {
  const service = { getLastShutdown: vi.fn(), stop: vi.fn(), restart: vi.fn() }
  return { lifecycleService: service, default: service }
})
vi.mock('@/services/domains/system/healthService', () => {
  const service = { getSystemStatus: vi.fn() }
  return { healthService: service, default: service }
})

import { lifecycleService } from '@/services/domains/system/lifecycleService'
import { healthService } from '@/services/domains/system/healthService'
import { useNotificationStore } from '@/stores/notificationStore'
import LifecycleCard from '../LifecycleCard'

function stub(managed_by: 'systemd' | 'launcher' | undefined) {
  vi.mocked(lifecycleService.getLastShutdown).mockResolvedValue({
    data: { state: 'clean', record: null },
  } as never)
  vi.mocked(lifecycleService.stop).mockResolvedValue({
    accepted: true,
    action: 'stop',
    reason: 'user-requested-stop',
    dropped: true,
  } as never)
  vi.mocked(healthService.getSystemStatus).mockResolvedValue({
    data: managed_by ? { managed_by } : {},
  } as never)
}

describe('LifecycleCard — the Stop copy under a unit', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    useNotificationStore.setState({ notifications: [] })
  })

  it('names the launcher when the launcher owns the process', async () => {
    stub('launcher')
    render(<LifecycleCard />)

    await userEvent.click(screen.getByRole('button', { name: 'Stop' }))

    await waitFor(() => {
      expect(screen.getByText(/\.\/cogitate\.sh start/)).toBeInTheDocument()
    })
    expect(screen.queryByText(/sudo systemctl start cogitate/)).not.toBeInTheDocument()
  })

  it('names the service command under cogitate.service', async () => {
    stub('systemd')
    render(<LifecycleCard />)

    await userEvent.click(screen.getByRole('button', { name: 'Stop' }))

    await waitFor(() => {
      expect(screen.getByText(/sudo systemctl start cogitate/)).toBeInTheDocument()
    })

    // The toast too: the card's own confirmation says the service is handling it.
    const dialog = screen.getByRole('dialog')
    await userEvent.click(
      Array.from(dialog.querySelectorAll('button')).find((b) => b.textContent === 'Stop')!,
    )
    await waitFor(() => {
      const notifications = useNotificationStore.getState().notifications
      expect(notifications[notifications.length - 1]?.message).toBe(
        'The service is stopping the application. This page will stop responding.',
      )
    })
  })

  it('keeps the launcher wording when the read fails', async () => {
    stub(undefined)
    render(<LifecycleCard />)

    await userEvent.click(screen.getByRole('button', { name: 'Stop' }))

    await waitFor(() => {
      expect(screen.getByText(/\.\/cogitate\.sh start/)).toBeInTheDocument()
    })
  })
})
