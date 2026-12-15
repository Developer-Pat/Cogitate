/**
 * The cross-tab harness — the channel and its two message kinds.
 *
 * The reload message is the frontend mode switch's coordinated reload
 * (Phase C). These pin the message shape and the channel-opening rule: the
 * reload must be posted even when the publishing tab has no subscriber of its
 * own, or it is silently dropped.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { CrossTabHarness, type CrossTabMessage } from '../crossTab'

class FakeBroadcastChannel {
  static instances: FakeBroadcastChannel[] = []
  name: string
  onmessage: ((ev: MessageEvent) => void) | null = null
  posted: unknown[] = []

  constructor(name: string) {
    this.name = name
    FakeBroadcastChannel.instances.push(this)
  }

  postMessage(data: unknown) {
    this.posted.push(data)
  }

  close() {}

  /** a message from ANOTHER tab (BroadcastChannel never echoes to the poster). */
  deliver(data: unknown) {
    this.onmessage?.({ data } as MessageEvent)
  }
}

describe('crossTab harness', () => {
  beforeEach(() => {
    FakeBroadcastChannel.instances = []
    vi.stubGlobal('BroadcastChannel', FakeBroadcastChannel)
  })

  it('publishes a reload message on the cogitate-tabs channel', () => {
    const harness = new CrossTabHarness()
    harness.publishReload('mode-switch')

    expect(FakeBroadcastChannel.instances).toHaveLength(1)
    const channel = FakeBroadcastChannel.instances[0]
    expect(channel.name).toBe('cogitate-tabs')
    expect(channel.posted).toHaveLength(1)
    expect(channel.posted[0]).toMatchObject({ type: 'reload', reason: 'mode-switch' })
    expect(typeof (channel.posted[0] as { ts: number }).ts).toBe('number')
  })

  it('delivers a message from another tab to subscribers, and stops after unsubscribe', () => {
    const harness = new CrossTabHarness()
    const seen: CrossTabMessage[] = []
    const stop = harness.subscribe((m) => seen.push(m))
    const channel = FakeBroadcastChannel.instances[0]

    channel.deliver({ type: 'reload', reason: 'mode-switch', ts: 1 })
    expect(seen).toHaveLength(1)
    expect(seen[0].type).toBe('reload')

    stop()
    channel.deliver({ type: 'reload', reason: 'mode-switch', ts: 2 })
    expect(seen).toHaveLength(1)
  })
})
