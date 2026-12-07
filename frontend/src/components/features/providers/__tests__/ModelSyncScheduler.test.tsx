/**
 * comp 22 / D4 — the interval is chosen BEFORE sync exists.
 *
 * The select was `disabled={!schedule?.sync_enabled}`, so a provider with no schedule could only be
 * enabled at the component's seeded default (168h); picking 1h took a second save. And the seed ran
 * once, at mount — a schedule that arrived a moment later (the hook fetches it) never reached the
 * control, so an enabled provider could be saved at the WRONG interval.
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@/test/test-utils'
import ModelSyncScheduler from '../ModelSyncScheduler'

const SCHEDULE_1H = {
  provider_id: 2,
  sync_interval_hours: 1,
  last_sync_at: null,
  next_sync_at: null,
  sync_enabled: true,
  last_sync_status: 'success',
}

describe('ModelSyncScheduler — the interval before enabling', () => {
  it('lets the interval be picked while no schedule exists, and enables at that value', async () => {
    const onSetSchedule = vi.fn().mockResolvedValue(undefined)
    render(
      <ModelSyncScheduler
        providerId={3}
        providerName="deepseek"
        schedule={null}
        syncStatus={null}
        onSetSchedule={onSetSchedule}
      />
    )

    const select = screen.getByRole('combobox', { name: /sync interval/i }) as HTMLSelectElement
    expect(select.disabled).toBe(false)

    fireEvent.change(select, { target: { value: '1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Enable Sync' }))

    expect(onSetSchedule).toHaveBeenCalledWith(1)
  })

  it('shows the interval the server holds, even when the schedule arrives after mount', () => {
    const { rerender } = render(
      <ModelSyncScheduler providerId={2} providerName="openrouter" schedule={null} syncStatus={null} onSetSchedule={vi.fn()} />
    )
    expect((screen.getByRole('combobox', { name: /sync interval/i }) as HTMLSelectElement).value).toBe('168')

    rerender(
      <ModelSyncScheduler providerId={2} providerName="openrouter" schedule={SCHEDULE_1H} syncStatus={null} onSetSchedule={vi.fn()} />
    )

    expect((screen.getByRole('combobox', { name: /sync interval/i }) as HTMLSelectElement).value).toBe('1')
  })
})
