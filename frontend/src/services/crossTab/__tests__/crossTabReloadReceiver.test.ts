/**
 * The coordinated reload's receiving half (the mode switch, Phase C).
 *
 * A receiving tab reloads on a reload message and AT MOST ONCE per mount; it
 * ignores other message types; and it never hears its own announcement
 * (BroadcastChannel does not deliver to the poster — the fake below models
 * that by only delivering what a test dispatches explicitly).
 */
import { describe, it, expect, vi, beforeAll, afterEach } from 'vitest'
import { enableCrossTabReloadReceiver } from '../crossTabReloadReceiver'

class FakeBroadcastChannel {
  static instances: FakeBroadcastChannel[] = []
  name: string
  onmessage: ((ev: MessageEvent) => void) | null = null

  constructor(name: string) {
    this.name = name
    FakeBroadcastChannel.instances.push(this)
  }

  postMessage() {}
  close() {}

  deliver(data: unknown) {
    this.onmessage?.({ data } as MessageEvent)
  }
}

const channel = () => FakeBroadcastChannel.instances[0]

describe('the cross-tab reload receiver', () => {
  let stop: (() => void) | null = null

  beforeAll(() => {
    vi.stubGlobal('BroadcastChannel', FakeBroadcastChannel)
  })

  afterEach(() => {
    stop?.()
    stop = null
  })

  it('reloads this tab when another tab announces a reload', () => {
    const reload = vi.fn()
    stop = enableCrossTabReloadReceiver(reload)

    channel().deliver({ type: 'reload', reason: 'mode-switch', ts: 1 })

    expect(reload).toHaveBeenCalledTimes(1)
  })

  it('ignores every other message type', () => {
    const reload = vi.fn()
    stop = enableCrossTabReloadReceiver(reload)

    channel().deliver({ type: 'notify', kind: 'error', source: 's', messageType: 'error', title: 't', message: 'm', ts: 1 })

    expect(reload).not.toHaveBeenCalled()
  })

  it('reloads at most once per mount — a duplicate signal cannot double-navigate', () => {
    const reload = vi.fn()
    stop = enableCrossTabReloadReceiver(reload)

    channel().deliver({ type: 'reload', reason: 'mode-switch', ts: 1 })
    channel().deliver({ type: 'reload', reason: 'mode-switch', ts: 2 })

    expect(reload).toHaveBeenCalledTimes(1)
  })

  it('stopped after unsubscribe', () => {
    const reload = vi.fn()
    const stopNow = enableCrossTabReloadReceiver(reload)
    stopNow()

    channel().deliver({ type: 'reload', reason: 'mode-switch', ts: 1 })

    expect(reload).not.toHaveBeenCalled()
  })
})
