/**
 * crossTab - the TAB-SERVICES harness (2026-08-28).
 *
 * The BroadcastChannel wrapper. The SESSION-CONTEXT service sits
 * on this (the inter-tab engage-context). The presence-registry +
 * the focus-message went OUT with the smart-tab experiment (the
 * user's call - the simple new-tab model!).
 *
 * The channel-name: 'cogitate-tabs'. Same-origin only.
 */

export interface NotifyMessage {
  type: 'notify'
  eventId?: string
  kind: string
  source: string
  messageType: string
  title: string
  message: string
  ts: number
}

/**
 * Ask every OTHER tab to reload the page — the frontend mode switch's
 * coordinated reload (the new build is serving on the same origin).
 */
export interface ReloadMessage {
  type: 'reload'
  /** Why the reload was asked for ('mode-switch'). */
  reason: string
  ts: number
}

export type CrossTabMessage = NotifyMessage | ReloadMessage

const CHANNEL_NAME = 'cogitate-tabs'

/**
 * THE CROSS-TAB HARNESS: the singleton channel + the message pump.
 */
export class CrossTabHarness {
  private channel: BroadcastChannel | null = null
  private listeners = new Set<(msg: CrossTabMessage) => void>()

  /** subscribe to the cross-tab messages. */
  subscribe(fn: (msg: CrossTabMessage) => void): () => void {
    this.listeners.add(fn)
    this.ensureChannel()
    return () => this.listeners.delete(fn)
  }

  /** publish a local notification so the OTHER tabs' centers see it. */
  publishNotify(notify: Omit<NotifyMessage, 'type' | 'ts'>) {
    this.channel?.postMessage({
      type: 'notify',
      ...notify,
      ts: Date.now(),
    } satisfies NotifyMessage)
  }

  /**
   * ask the OTHER tabs to reload. `ensureChannel` first: the publisher may have
   * no subscriber of its own (a tab on the Dashboard is subscribed at boot, but
   * the channel must not silently drop the message if it is not).
   * BroadcastChannel never delivers to the posting context, so the initiator
   * cannot hear its own signal — it reloads itself, once.
   */
  publishReload(reason: string) {
    this.ensureChannel()
    this.channel?.postMessage({
      type: 'reload',
      reason,
      ts: Date.now(),
    } satisfies ReloadMessage)
  }

  private ensureChannel() {
    if (this.channel) return
    this.channel = new BroadcastChannel(CHANNEL_NAME)
    this.channel.onmessage = (ev: MessageEvent) => {
      const msg = ev.data as CrossTabMessage | undefined
      if (!msg || typeof msg !== 'object') return
      this.listeners.forEach((fn) => fn(msg))
    }
  }
}

/** the singleton. */
export const crossTab = new CrossTabHarness()
