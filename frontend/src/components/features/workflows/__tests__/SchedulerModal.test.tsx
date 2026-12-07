/**
 * SchedulerModal — a refused save must report (comp 105).
 *
 * The failure used to land in `const [, setError]` — a state nothing rendered — and the save itself read
 * no response envelope, so `updateTrigger`'s `{error}` resolved like a success and `onSaved` fired over a
 * refused PUT. Now the service refuses and the modal toasts; these pin both halves.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react'
import SchedulerModal from '../SchedulerModal'
import { triggerService } from '@/services/domains/llm/triggerService'
import { useNotificationStore } from '@/stores/notificationStore'

vi.mock('@/components/ui/Modal', () => ({
  default: ({ children }: { children: React.ReactNode }) => <div role="dialog">{children}</div>,
}))

vi.mock('@/services/domains/llm/triggerService', () => ({
  triggerService: { updateTrigger: vi.fn() },
}))

const trigger = { id: 'trigger-1', name: 'Daily briefing', cron: '0 9 * * *' }

describe('SchedulerModal', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    useNotificationStore.setState({ notifications: [] })
  })

  afterEach(() => {
    cleanup()
  })

  it('saves through the trigger service and reports the new cron', async () => {
    vi.mocked(triggerService.updateTrigger).mockResolvedValue({ data: {}, status: 200, timestamp: '' } as never)
    const onSaved = vi.fn()

    render(<SchedulerModal trigger={trigger} onClose={vi.fn()} onSaved={onSaved} />)
    fireEvent.click(screen.getByText('Save Schedule'))

    await waitFor(() => {
      expect(onSaved).toHaveBeenCalledWith('0 9 * * *')
    })
    expect(triggerService.updateTrigger).toHaveBeenCalledWith('trigger-1', { config: { cron: '0 9 * * *' } })
  })

  it('toasts the refusal and does not report a save', async () => {
    vi.mocked(triggerService.updateTrigger).mockRejectedValue(
      new Error('Trigger validation failed: cron must have 5 parts'),
    )
    const onSaved = vi.fn()

    render(<SchedulerModal trigger={trigger} onClose={vi.fn()} onSaved={onSaved} />)
    fireEvent.click(screen.getByText('Save Schedule'))

    await waitFor(() => {
      const notifications = useNotificationStore.getState().notifications
      expect(notifications.some((n) => n.title === 'Schedule')).toBe(true)
      expect(
        notifications.some((n) => (n.message ?? '').includes('cron must have 5 parts')),
      ).toBe(true)
    })
    expect(onSaved).not.toHaveBeenCalled()
    // the dialog stays open for a retry
    expect(screen.getByText('Save Schedule')).toBeTruthy()
  })
})
