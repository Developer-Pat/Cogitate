import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@/test/test-utils'
import Messages from '../Messages'
import { useMessageStore } from '@/stores/messageStore'

function seed(n: number) {
  useMessageStore.setState({
    messages: Array.from({ length: n }, (_, i) => ({
      id: `m-${i}`,
      kind: 'app-notify',
      source: 'app',
      type: 'info' as const,
      title: `Message ${i}`,
      message: 'body',
      timestamp: Date.now() - i,
      read: false,
    })),
    tombstones: [],
    tombstoneTimestamps: {},
  })
}

function confirmDialog(): HTMLElement | null {
  return document.querySelector('dialog.modal[open]') as HTMLElement | null
}

describe('Messages — Clear all asks first (ruled A, 2026-12-19)', () => {
  beforeEach(() => {
    localStorage.clear()
    useMessageStore.setState({ messages: [], tombstones: [], tombstoneTimestamps: {} })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }))
  })

  it('one press opens the confirm — nothing is cleared until it is confirmed', async () => {
    seed(3)
    render(<Messages />)
    fireEvent.click(screen.getByRole('button', { name: /clear all/i }))

    await waitFor(() => expect(confirmDialog()).toBeTruthy())
    expect(useMessageStore.getState().messages).toHaveLength(3)
    expect(confirmDialog()!.textContent).toContain('Clear all messages?')

    fireEvent.click(Array.from(confirmDialog()!.querySelectorAll('button')).find((b) => b.textContent?.trim() === 'Cancel')!)
    expect(useMessageStore.getState().messages).toHaveLength(3)
    expect(confirmDialog()).toBeFalsy()
  })

  it('confirming clears this browser\'s queue', async () => {
    seed(3)
    render(<Messages />)
    fireEvent.click(screen.getByRole('button', { name: /clear all/i }))
    await waitFor(() => expect(confirmDialog()).toBeTruthy())

    const confirm = Array.from(confirmDialog()!.querySelectorAll('button')).find(
      (b) => b.textContent?.trim() === 'Clear all',
    )!
    fireEvent.click(confirm)
    await waitFor(() => expect(useMessageStore.getState().messages).toHaveLength(0))
  })
})
