import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { renderHook, waitFor, cleanup } from '@testing-library/react'

vi.mock('@/services/domains/llm/workflowService', () => ({
  workflowService: { getWorkflowToasts: vi.fn() },
}))

import { useWorkflowToasts } from '../useWorkflowToasts'
import { workflowService } from '@/services/domains/llm/workflowService'
import { useMessageStore } from '@/stores/messageStore'
import { useNotificationStore } from '@/stores/notificationStore'

const getToasts = workflowService.getWorkflowToasts as unknown as ReturnType<typeof vi.fn>

// newest-first, as GET /workflows/toasts returns them
const backlog = Array.from({ length: 8 }, (_, i) => ({
  product_type: 'market_alert',
  title: `Product ${i}`,
  source_template: 'monitor-market-5min',
  created_at: `2026-12-18T20:0${i}:00Z`,
}))

function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((r) => {
    resolve = r
  })
  return { promise, resolve }
}

describe('useWorkflowToasts — the double poll (ruled A, 2026-12-19)', () => {
  beforeEach(() => {
    useMessageStore.setState({ messages: [], tombstones: [], tombstoneTimestamps: {} })
    useNotificationStore.getState().clearNotifications()
    localStorage.clear()
    getToasts.mockReset()
  })

  afterEach(() => {
    cleanup()
  })

  it('a backlog of 8 becomes ONE summary message', async () => {
    getToasts.mockResolvedValue({ data: { toasts: backlog, total: backlog.length } })
    const { unmount } = renderHook(() => useWorkflowToasts(true, 15000))

    await waitFor(() => expect(useMessageStore.getState().messages).toHaveLength(1))
    expect(useMessageStore.getState().messages[0].title).toContain('8 new reports')
    expect(getToasts).toHaveBeenCalledTimes(1)
    expect(localStorage.getItem('workflow_toast_cursor')).toBe(backlog[0].created_at)
    unmount()
  })

  it('a second poll launched while the first is still in flight is dropped — one summary, one request', async () => {
    // StrictMode (dev) mounts the effect twice: two polls race the SAME backlog — the first
    // emits the summary and advances the cursor, the second (cursor now advanced) computed
    // isBacklog=false and emitted every item: 8 entries -> 9 messages. The test reproduces the
    // race by re-running the effect (an interval change) while the first request is pending.
    const first = deferred<unknown>()
    const second = deferred<unknown>()
    getToasts.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise)

    const { rerender, unmount } = renderHook(
      ({ interval }: { interval: number }) => useWorkflowToasts(true, interval),
      { initialProps: { interval: 15000 } },
    )
    await waitFor(() => expect(getToasts).toHaveBeenCalledTimes(1))
    rerender({ interval: 14999 })

    first.resolve({ data: { toasts: backlog, total: backlog.length } })
    await waitFor(() => expect(useMessageStore.getState().messages).toHaveLength(1))
    second.resolve({ data: { toasts: backlog, total: backlog.length } })
    await new Promise((r) => setTimeout(r, 20))

    expect(getToasts).toHaveBeenCalledTimes(1)
    const messages = useMessageStore.getState().messages
    expect(messages).toHaveLength(1)
    expect(messages[0].title).toContain('8 new reports')
    expect(localStorage.getItem('workflow_toast_cursor')).toBe(backlog[0].created_at)
    unmount()
  })

  it('a small first backlog (<= 3) still gets one toast per item', async () => {
    const few = backlog.slice(0, 2)
    getToasts.mockResolvedValue({ data: { toasts: few, total: few.length } })
    const { unmount } = renderHook(() => useWorkflowToasts(true, 15000))

    await waitFor(() => expect(useMessageStore.getState().messages).toHaveLength(2))
    expect(getToasts).toHaveBeenCalledTimes(1)
    unmount()
  })
})
