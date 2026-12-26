/**
 * ExaChat's SOCKET WIRING (2026-12-12 — the queue item *EXACHAT HAS NO MOUNTED-COMPONENT TEST*).
 *
 * WHY THIS FILE EXISTS. `exaSocketPolicy.ts` states the rule — an `inactive` answer is a
 * STATE, so the socket stops and the surface says it ONCE — and five policy tests pin the
 * two pure functions. But the defect the policy was written for (the user's "loop of
 * messaging": a toast per second) lived in the WIRING: the latch ref, the close guard, the
 * one-note budget and the post-activation reopen all sit in `ExaChat.tsx`. Deleting
 * `shouldReconnectOnClose` from its `onclose` restores the storm with every policy test
 * still green — so the pin has to be mounted.
 *
 * WHAT IS STUBBED, AND WHY IT IS NOT CHEATING. The page's subject here is the socket: its
 * children (the chat surface, the composer, the trace overlay) fetch their own data on
 * mount and would turn this into a test of five other pages. They are stubbed to marker
 * text; the page's own effects, refs, timers and socket stay real. The services the page
 * CALLS are stubbed at the module boundary (the house rule: mock the module, spread the
 * real exports, so the pure helpers — `modelAskFrom` — stay real).
 *
 * THE THREE CASES ARE A SET, and two of them exist to keep the third honest:
 *   - `inactive` then close  -> exactly ONE note, and NO second socket, after several
 *     backoff windows. This is the fix.
 *   - `ready` then close     -> a SECOND socket inside the first backoff window. This is
 *     the auto-reconnect the fix must not have disabled; without it, "no new socket"
 *     passes just as well on a page that never reconnects at all.
 *   - activation             -> the latch LIFTS: a fresh socket, and the next `inactive`
 *     may speak again (the one-note budget refills). Without this, a latch that never
 *     resets would silently mute the notice for the rest of the visit.
 */

import { render, screen, act, waitFor, cleanup } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';

// ── the socket double ────────────────────────────────────────────────────────────────────
// `close()` here is the PAGE asking to close; `serverClose()` is the server hanging up,
// which is the direction that fires `onclose` and therefore the reconnect path.
class FakeWebSocket {
  static instances: FakeWebSocket[] = [];
  static OPEN = 1;
  static CLOSED = 3;
  url: string;
  readyState = 0;
  sent: string[] = [];
  onopen: (() => void) | null = null;
  onmessage: ((ev: MessageEvent) => void) | null = null;
  onerror: ((ev: Event) => void) | null = null;
  onclose: (() => void) | null = null;
  constructor(url: string) {
    this.url = url;
    FakeWebSocket.instances.push(this);
  }
  send(data: string) { this.sent.push(data); }
  close() { this.readyState = FakeWebSocket.CLOSED; }
  serverOpen() { this.readyState = FakeWebSocket.OPEN; this.onopen?.(); }
  serverEmit(msg: unknown) { this.onmessage?.({ data: JSON.stringify(msg) } as MessageEvent); }
  serverClose() { this.readyState = FakeWebSocket.CLOSED; this.onclose?.(); }
}

// ── the module boundary ──────────────────────────────────────────────────────────────────
vi.mock('../../services/externalAgentService', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../services/externalAgentService')>();
  return {
    ...actual,
    getExternalAgentConfig: vi.fn().mockResolvedValue({ image: '' }),
    getExternalAgentStatus: vi.fn().mockResolvedValue({ enabled: true, blocked_reason: null }),
    activateExa: vi.fn().mockResolvedValue({
      enabled: true, runnable: true, needs_model: false, blocked_reason: null,
    }),
    deactivateExa: vi.fn().mockResolvedValue({
      enabled: false, runnable: false, blocked_reason: null,
    }),
    updateExaModel: vi.fn(),
  };
});

vi.mock('../../services/domain/SessionService', () => ({
  SessionService: class {
    loadSessions = vi.fn().mockResolvedValue([]);
    createSession = vi.fn().mockResolvedValue({ id: 'sess-1' });
  },
}));

vi.mock('../../services/domain/ttsConfigService', () => ({
  ttsConfigService: { getConfig: vi.fn().mockResolvedValue({ enabled: false }) },
}));

// The SSE feed: the page subscribes on mount and that opens a real stream. Its own
// behaviour is covered where it lives; here it must simply not reach the network.
vi.mock('../../services/messagingFeed', () => ({
  addTopics: vi.fn(),
  removeTopics: vi.fn(),
}));

// The children: marker-only, so the page's own wiring is what renders and what can fail.
vi.mock('../../components/features/agentInteraction/ChatInterface', () => ({
  default: () => <div>composer</div>,
}));
vi.mock('../../components/features/agentInteraction/ResponseStream', () => ({
  default: () => <div>transcript</div>,
}));
vi.mock('../../components/features/agentInteraction/SessionManager', () => ({
  default: () => <div>sessions</div>,
}));
vi.mock('../../components/features/agentInteraction/CognitiveTraceDebugOverlay', () => ({
  default: () => null,
}));
vi.mock('../../components/features/exa/ExaModelAskDialog', () => ({
  default: () => null,
}));
vi.mock('../../components/help', () => ({
  HelpButton: () => null,
}));

import ExaChat from '../ExaChat';
import { activateExa, deactivateExa } from '../../services/externalAgentService';
import { useNotificationStore } from '../../stores/notificationStore';

const notes = (title: string) =>
  useNotificationStore.getState().notifications.filter((n) => n.title === title);

/**
 * THE CLOCK AND THE TOAST. The store dismisses a notification after its `duration`
 * (5 s), so a 30 s fake clock — the measurement the acceptance needs, several backoff
 * windows — EMPTIES the live list. Counting what was SAID is the honest measure, and it
 * is also the sharper one: the defect was a sentence REPEATED, and a repeat is an
 * `addNotification` call, never a surviving row.
 */
let said: Array<{ title?: string }> = [];
const sentenceCount = (title: string) => said.filter((n) => n.title === title).length;

/**
 * THE ONE REAL ACTION, CAPTURED ONCE. `said` is module-level, so a wrapper built in
 * `beforeEach` from the CURRENT action chains onto the previous test's wrapper — and every
 * earlier wrapper pushes into the same array, so one call lands three times by the third
 * test (measured: 3 notices from 3 tests' worth of nesting). Capture the store's own
 * function at module load and always call THAT.
 */
const originalAddNotification = useNotificationStore.getState().addNotification;

/** Mount and let the page's own mount promises land. */
const mount = async () => {
  await act(async () => { render(<ExaChat />); });
  await act(async () => { await Promise.resolve(); });
  await waitFor(() => expect(FakeWebSocket.instances.length).toBe(1));
  return FakeWebSocket.instances[0];
};

describe('ExaChat — the inactive gate at the wiring', () => {
  beforeEach(() => {
    FakeWebSocket.instances = [];
    said = [];
    vi.stubGlobal('WebSocket', FakeWebSocket as unknown as typeof WebSocket);
    vi.useFakeTimers({ shouldAdvanceTime: true });
    useNotificationStore.setState({ notifications: [], soundMutedIds: [] });
    useNotificationStore.setState({
      addNotification: (n) => { said.push(n); originalAddNotification(n); },
    });
  });

  afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('an inactive answer says it ONCE and the socket stops for good', async () => {
    const ws = await mount();

    await act(async () => {
      ws.serverOpen();
      ws.serverEmit({ type: 'status', status: 'inactive', message: 'Exa is switched off.' });
    });
    await act(async () => { ws.serverClose(); });

    // The user's screen: ONE card, immediately.
    expect(notes('Exa is not active')).toHaveLength(1);

    // Several backoff windows: 1s, 2s, 4s, 8s, 16s — the storm's shape was one attempt a
    // second, so 30s of clock is many more attempts than the defect ever needed.
    await act(async () => { await vi.advanceTimersByTimeAsync(30_000); });

    expect(sentenceCount('Exa is not active')).toBe(1);
    expect(FakeWebSocket.instances).toHaveLength(1);
  });

  it('the cold start says what it is waiting for, and the ready frame takes it down', async () => {
    const ws = await mount();

    // Nothing is claimed before the router says it is starting.
    expect(screen.queryByRole('status')).toBeNull();

    await act(async () => {
      ws.serverOpen();
      ws.serverEmit({ type: 'status', status: 'connecting' });
    });

    const note = screen.getByRole('status');
    expect(note.textContent).toContain('Starting Exa’s runtime');
    expect(note.textContent).toContain('half a minute');

    // THE FRAME THAT ENDS THE WAIT IS WHAT TAKES THE SENTENCE DOWN — a note that
    // outlived its wait would be a lie on a page that is ready.
    await act(async () => { ws.serverEmit({ type: 'status', status: 'ready' }); });
    expect(screen.queryByRole('status')).toBeNull();
  });

  it('a close while Exa is live still reconnects — the guard must not disable the heal', async () => {
    const ws = await mount();

    await act(async () => {
      ws.serverOpen();
      ws.serverEmit({ type: 'status', status: 'ready' });
    });
    await act(async () => { ws.serverClose(); });

    // The first backoff window is 1s; the second socket must exist inside it.
    await act(async () => { await vi.advanceTimersByTimeAsync(1_100); });

    expect(FakeWebSocket.instances).toHaveLength(2);
    expect(sentenceCount('Exa is not active')).toBe(0);
  });

  it('activation lifts the latch: a fresh socket, and the next inactive may speak again', async () => {
    const ws = await mount();

    await act(async () => {
      ws.serverOpen();
      ws.serverEmit({ type: 'status', status: 'inactive', message: 'Exa is switched off.' });
    });
    await act(async () => { ws.serverClose(); });
    await act(async () => { await vi.advanceTimersByTimeAsync(5_000); });
    expect(FakeWebSocket.instances).toHaveLength(1);

    // The user presses Activate: the page reopens the socket by hand (the server-side
    // gate lifted, so the state is stale and the page must not stay deaf).
    await act(async () => {
      (activateExa as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
        enabled: true, runnable: true, needs_model: false, blocked_reason: null,
      });
      await screen.findByText('Activate Exa').then((btn) => btn.click());
      await Promise.resolve();
    });
    await act(async () => { await vi.advanceTimersByTimeAsync(100); });

    expect(FakeWebSocket.instances).toHaveLength(2);

    // …and the budget refilled: a second `inactive` is a NEW fact, not a repeat.
    const fresh = FakeWebSocket.instances[1];
    await act(async () => {
      fresh.serverOpen();
      fresh.serverEmit({ type: 'status', status: 'inactive', message: 'Still off.' });
    });
    await act(async () => { fresh.serverClose(); });
    await act(async () => { await vi.advanceTimersByTimeAsync(30_000); });

    expect(sentenceCount('Exa is not active')).toBe(2);
    expect(FakeWebSocket.instances).toHaveLength(2);
  });

  it('an unrunnable answer is a state: the reason shows and the socket stops for good', async () => {
    // THE RUNTIME GATE (2026-12-19): on a box with no runtime the server probes, answers
    // `unrunnable` and closes — the page must show the reason and must NOT reconnect into the
    // spawn-retry loop the express-3 measurement saw (13 attempts in ~80 s).
    const ws = await mount();

    await act(async () => {
      ws.serverOpen();
      ws.serverEmit({ type: 'status', status: 'unrunnable', message: "'hermes' is not on PATH — nothing answers to it here." });
    });
    await act(async () => { ws.serverClose(); });
    await act(async () => { await vi.advanceTimersByTimeAsync(30_000); });

    expect(screen.getByText('Exa cannot run here yet')).toBeTruthy();
    expect(screen.getByText(/nothing answers to it here/)).toBeTruthy();
    expect(FakeWebSocket.instances).toHaveLength(1);
  });

  it('the header toggle switches Exa off in place — one button, no other page', async () => {
    const ws = await mount();
    await act(async () => {
      ws.serverOpen();
      ws.serverEmit({ type: 'status', status: 'ready' });
    });

    const toggle = await screen.findByText('Deactivate Exa');
    await act(async () => {
      (deactivateExa as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
        enabled: false, runnable: false, blocked_reason: null,
      });
      toggle.click();
      await Promise.resolve();
    });
    await act(async () => { await vi.advanceTimersByTimeAsync(30_000); });

    expect(deactivateExa).toHaveBeenCalledTimes(1);
    expect(screen.getByText('Exa is not active')).toBeTruthy();
    expect(screen.getByText('Activate Exa')).toBeTruthy();
    expect(FakeWebSocket.instances).toHaveLength(1);
  });
});
