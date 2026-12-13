/**
 * AgentPanel halt path (INCIDENT 2026-08-13):
 * 1. The Stop button is NOT disabled by the busy/input-freeze state —
 *    it replaces Send while busy, has no disabled prop, and stays
 *    clickable even though the input textarea is disabled.
 * 2. Clicking Stop sends {"type":"cancel"} over the WS.
 * 3. The "cancelled" status clears busy and appends "⏹ Stopped.".
 */

import { render, screen, fireEvent, act, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { useNotificationStore } from '@/stores/notificationStore';
import { AgentPanel } from '../AgentPanel';
import { STARTING_NOTE } from '@/services/exaSocketPolicy';

class FakeWebSocket {  url: string;

  static instances: FakeWebSocket[] = [];
  static OPEN = 1;
  static CLOSED = 3;
  sent: string[] = [];
  readyState: number = FakeWebSocket.OPEN;
  onopen: (() => void) | null = null;
  onmessage: ((ev: MessageEvent) => void) | null = null;
  onerror: ((ev: Event) => void) | null = null;
  onclose: (() => void) | null = null;
  constructor(url: string) {
    this.url = url
    FakeWebSocket.instances.push(this);
  }
  send(data: string) {
    this.sent.push(data);
  }
  close() {
    this.readyState = FakeWebSocket.CLOSED;
  }
  // test helpers
  // `readyState` moves with the event: the panel's own `open()` guards on
  // `readyState > WebSocket.OPEN`, so a fake that fires `onopen` while still CONNECTING
  // makes the panel believe the dead socket is still opening and it never reconnects.
  open() {
    this.readyState = FakeWebSocket.OPEN;
    act(() => this.onopen?.());
  }
  emit(msg: unknown) {
    act(() => this.onmessage?.({ data: JSON.stringify(msg) } as MessageEvent));
  }
  /** The SERVER hanging up — the direction that fires `onclose` and the reconnect. */
  serverClose() {
    this.readyState = FakeWebSocket.CLOSED;
    act(() => this.onclose?.());
  }
}

describe('AgentPanel halt path', () => {
  beforeEach(() => {
    FakeWebSocket.instances = [];
    vi.stubGlobal('WebSocket', FakeWebSocket as unknown as typeof WebSocket);
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('Stop button is clickable while busy even though the input is frozen', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open(); // connected
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });

    // type + send a prompt -> busy
    const textbox = screen.getByPlaceholderText(/Ask Exa|Connecting/);
    fireEvent.change(textbox, { target: { value: 'hello' } });
    fireEvent.click(screen.getByText('Send'));

    // busy: Send is replaced by Stop; input is DISABLED (frozen)
    expect(screen.getByText('Stop')).toBeTruthy();
    expect((screen.getByPlaceholderText(/Ask Exa|Connecting/) as HTMLInputElement).disabled).toBe(true);

    // the Stop button itself must NOT be disabled — this is the whole point
    const stopBtn = screen.getByText('Stop').closest('button') as HTMLButtonElement;
    expect(stopBtn.disabled).toBe(false);

    // click Stop -> cancel message sent
    fireEvent.click(stopBtn);
    expect(ws.sent).toContain(JSON.stringify({ type: 'cancel' }));

    // server confirms cancelled -> busy clears, note appears
    ws.emit({ type: 'status', status: 'cancelled' });
    await waitFor(() => expect(screen.getByText(/⏹ Stopped/)).toBeTruthy());
    expect(screen.getByText('Send')).toBeTruthy();
  });

  it('Force Kill is available while busy (not frozen) and sends nuke with two-click confirm', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });

    // type + send -> busy (input frozen, Stop shown)
    const textbox = screen.getByPlaceholderText(/Ask Exa|Connecting/);
    fireEvent.change(textbox, { target: { value: 'hello' } });
    fireEvent.click(screen.getByText('Send'));
    expect(screen.getByText('Stop')).toBeTruthy();

    // Force Kill is present and clickable — never disabled by busy
    const nukeBtn = screen.getByText('⚠ Force Kill').closest('button') as HTMLButtonElement;
    expect(nukeBtn.disabled).toBe(false);
    // two-click confirm: first click asks, does NOT send
    fireEvent.click(nukeBtn);
    expect(screen.getByText('Yes, kill')).toBeTruthy();
    expect(ws.sent.some((s) => s.includes('nuke'))).toBe(false);
    // confirm -> nuke sent
    fireEvent.click(screen.getByText('Yes, kill'));
    expect(ws.sent.some((s) => s.includes('nuke'))).toBe(true);
  });

  it('Copy captures the full transcript including tool activity', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });

    // user message + assistant text + tool activity + done
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: 'message', text: 'investigating…' }) } as MessageEvent);
    });
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: 'tool_call', update: { kind: 'terminal', title: 'grep logs' } }) } as MessageEvent);
    });
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: 'tool_call', update: { kind: 'terminal', title: 'sqlite query' } }) } as MessageEvent);
    });
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: 'message', text: ' all done' }) } as MessageEvent);
    });
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: 'done', reply: 'investigating… all done' }) } as MessageEvent);
    });

    // stub clipboard
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    fireEvent.click(screen.getByText('Copy'));
    await waitFor(() => expect(writeText).toHaveBeenCalled());
    const copied = writeText.mock.calls[0][0] as string;
    expect(copied).toContain('investigating…');
    expect(copied).toContain('grep logs');
    expect(copied).toContain('sqlite query');
    expect(copied).toContain('all done');
  });

  it('Diagnose is hidden when the panel opens with a context hand-off', async () => {
    // opened from Macros -> the situation is the hand-off; Diagnose
    // (a Chat-situation button) must not be shown
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel', { detail: { context: 'macros' } })));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
    await waitFor(() => expect(screen.getByText(/Ask Exa: Macros/)).toBeTruthy());
    expect(screen.queryByText('Diagnose')).toBeNull();
  });

  it('Diagnose is available on a plain (no-context) open and supersedes nothing — ONE prompt', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
    await waitFor(() => expect(screen.getByText('Diagnose')).toBeTruthy());
    // Diagnose then Send in the same tick — busyRef blocks the second
    fireEvent.click(screen.getByText('Diagnose'));
    expect(screen.queryAllByText('Send').length).toBe(0); // busy -> Stop
    await waitFor(() => expect(ws.sent.filter((m) => m.includes('"type":"prompt"')).length).toBe(1));
    expect(ws.sent.find((m) => m.includes('"type":"prompt"'))!).toContain('DIAGNOSTIC HANDOFF');
  });

  it('macros hand-off embeds the macro-management skill', async () => {
    // stub the skill endpoint
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ name: 'cogitate-macro-management', body: 'SKILL BODY: macro system' }),
    }));
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel', { detail: { context: 'macros' } })));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
    // the pending hand-off appears; its Send carries the skill
    await waitFor(() => expect(screen.getByText(/Ask Exa: Macros/)).toBeTruthy());
    await new Promise((r) => setTimeout(r, 50)); // let the fetch resolve
    expect(ws.sent.filter((m) => m.includes('"type":"prompt"')).length).toBe(0); // still no auto-fire
    // confirm: the sent prompt includes the skill body
    fireEvent.click(screen.getAllByText('Send')[0]); // the hand-off's inline Send
    await waitFor(() => expect(ws.sent.filter((m) => m.includes('"type":"prompt"')).length).toBe(1));
    const sent = ws.sent.find((m) => m.includes('"type":"prompt"'))!;
    expect(sent).toContain('cogitate-macro-management');
    expect(sent).toContain('SKILL BODY: macro system');
    vi.unstubAllGlobals();
  });

  it.each([
    // label matches the panel's ternary: macros→Macros, setup→Setup,
    // execution→Workflow Execution, else the raw ctx ('agents'→'Agents'
    // via the capitalized label helper, 'workflow' stays lowercase)
    ['agents', 'cogitate-create-agent', /Ask Exa: agents/, 'SKILL BODY: agent creation'],
    ['workflow', 'cogitate-create-workflow', /Ask Exa: workflow/, 'SKILL BODY: workflow creation'],
  ])('context hand-off embeds its skill (%s)', async (ctx, skillName, label, body) => {
    try {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ name: skillName, body }),
      }));
      render(<AgentPanel />);
      act(() => window.dispatchEvent(new CustomEvent('open-agent-panel', { detail: { context: ctx } })));
      const ws = FakeWebSocket.instances[0];
      ws.open();
      ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
      await waitFor(() => expect(screen.getByText(label)).toBeTruthy());
      await new Promise((r) => setTimeout(r, 50)); // let the fetch resolve
      expect(ws.sent.filter((m) => m.includes('"type":"prompt"')).length).toBe(0); // no auto-fire
      fireEvent.click(screen.getAllByText('Send')[0]); // the hand-off's inline Send
      await waitFor(() => expect(ws.sent.filter((m) => m.includes('"type":"prompt"')).length).toBe(1));
      const sent = ws.sent.find((m) => m.includes('"type":"prompt"'))!;
      expect(sent).toContain(skillName);
      expect(sent).toContain(body);
    } finally {
      vi.unstubAllGlobals(); // always restore — a leaked fetch mock
      // breaks later tests (the Save report test stubs its own fetch)
    }
  });

  it('typed prompt auto-discards pending hand-off — ONE send only (no queue)', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel', { detail: { context: 'macros' } })));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
    // pending hand-off is surfaced
    expect(screen.getByText(/Ask Exa: Macros/)).toBeTruthy();
    expect(ws.sent.filter((m) => m.includes('"type":"prompt"')).length).toBe(0); // NO auto-fire
    // user types their own prompt and sends
    const input = screen.getByPlaceholderText(/Ask Exa/);
    fireEvent.change(input, { target: { value: 'system status please' } });
    // Enter in the input fires the MAIN send path
    fireEvent.keyDown(input, { key: 'Enter' });
    // exactly ONE prompt sent (the typed one), hand-off discarded
    const prompts = ws.sent.filter((m) => m.includes('"type":"prompt"'));
    expect(prompts.length).toBe(1);
    expect(prompts[0]).toContain('system status please');
    expect(prompts[0]).not.toContain('MACROS');
  });

  it('renders assistant markdown as a table (not raw pipes)', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
    act(() => {
      ws.onmessage?.({
        data: JSON.stringify({
          type: 'message',
          text: '| Call | latency |\n|---|---|\n| #1 | 4.4s |',
        }),
      } as MessageEvent);
    });
    // the markdown table renders as an actual <table>, not raw pipe text
    const table = document.querySelector('.not-prose table');
    expect(table).toBeTruthy();
    expect(table?.textContent).toContain('4.4s');
    expect(screen.queryByText('| Call | latency |')).toBeNull();
  });

  it('Save persists the last assistant report (not the transcript)', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) });
    vi.stubGlobal('fetch', fetchMock);
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
    // assistant report + a stopped marker AFTER it
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: 'message', text: '# Status\n\nAll healthy.' }) } as MessageEvent);
    });
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: 'status', status: 'cancelled' }) } as MessageEvent);
    });
    fireEvent.click(screen.getByText('Save'));
    await waitFor(() =>
      expect(fetchMock.mock.calls.some(([u]) => String(u).includes('/report'))).toBe(true)
    );
    const [url, init] = fetchMock.mock.calls.find(([u]) => String(u).includes('/report'))!;
    expect(url).toBe('/api/v1/external-agent/report');
    const body = JSON.parse((init as RequestInit).body as string);
    expect(body.title).toContain('Exa Report');
    expect(body.body).toContain('All healthy.');
    expect(body.body).not.toContain('⏹');
    // the '✓ Saved' indicator re-renders after the report POST
    // resolves — waitFor it (the POST promise resolves on a later
    // microtask; racing it is what made this test flaky in full runs)
    await waitFor(() => expect(screen.getByText('✓ Saved')).toBeTruthy());
    vi.unstubAllGlobals();
  });

  it('time_limit status shows WHY the run stopped (not just Stopped)', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: 'message', text: 'working…' }) } as MessageEvent);
    });
    // the backend auto-stops the run at the cap
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: 'status', status: 'time_limit', message: 'Reached the 300s time limit — the run was stopped.' }) } as MessageEvent);
    });
    expect(screen.getByText(/Time limit reached/)).toBeTruthy();
    expect(screen.getByText(/300s time limit/)).toBeTruthy();
    expect(screen.queryByText('⏹ Stopped.')).toBeNull(); // NOT a user stop
  });

  it('shows the elapsed timer while busy', async () => {
    vi.useFakeTimers();
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
    // send a real prompt → busy becomes true → timer starts
    fireEvent.change(screen.getByPlaceholderText('Ask Exa…'), { target: { value: 'hi' } });
    fireEvent.click(screen.getByText('Send'));
    const spinner = screen.getByText(/thinking/);
    expect(spinner.textContent).toMatch(/0m 0\d?s/);
    act(() => { vi.advanceTimersByTime(65000); });
    expect(spinner.textContent).toMatch(/1m 05s/);
    vi.useRealTimers();
  });

  it('auto-reconnects after the WS closes', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws1 = FakeWebSocket.instances[0];
    ws1.open();
    // the socket dies (backend restart): readyState -> CLOSED, then
    // onclose fires. The panel's guard checks readyState > OPEN, so
    // the close MUST set readyState first (real browser behavior).
    ws1.close();
    act(() => {
      ws1.onclose?.();
    });
    // backoff: first retry after ~1s
    await new Promise((r) => setTimeout(r, 1200));
    const ws2 = FakeWebSocket.instances[1];
    expect(ws2).toBeTruthy(); // a NEW WebSocket was created
  });

  it('pending hand-off requires explicit Send — no auto-fire', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    // open with a macros context (already open; re-dispatch with context)
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel', { detail: { context: 'macros' } })));
    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });

    // the pending prompt is surfaced, NOT sent automatically
    await waitFor(() => expect(screen.getByText('🔍 Ask Exa: Macros')).toBeTruthy());
    expect(ws.sent.length).toBe(0); // nothing auto-fired

    // discard it — nothing is sent
    fireEvent.click(screen.getByText('Discard'));
    expect(ws.sent.length).toBe(0);
  });
});

/**
 * THE INACTIVE GATE AT THE PANEL'S WIRING (2026-12-12 — the queue item *EXACHAT HAS NO
 * MOUNTED-COMPONENT TEST*, the AgentPanel half).
 *
 * `exaSocketPolicy`'s five unit tests pin the two pure functions; what they cannot see is
 * the wiring, and the wiring is where the toast storm lived: the `inactiveRef` latch, the
 * `inactiveNotifiedRef` budget, the `shouldReconnectOnClose` guard in `onclose`, and the
 * latch reset in `open()`. Deleting any of the four leaves every policy test green.
 *
 * Counted as CALLS, not rows: the store dismisses a toast after 5 s, and the measurement
 * this needs is 60 s of clock (the panel's backoff runs 1-2-4-8-15 s before it caps).
 */
describe('AgentPanel — the inactive gate at the wiring', () => {
  const originalAddNotification = useNotificationStore.getState().addNotification;
  let said: Array<{ title?: string; message?: string }> = [];
  const notesToExa = () => said.filter((n) => n.title === 'Exa');

  beforeEach(() => {
    // THIS DESCRIBE IS A SIBLING of the halt-path one, so it does NOT inherit that
    // block's stub: without the three lines below the page gets jsdom's REAL WebSocket,
    // `instances[0]` is a socket left over from an earlier test, and every assertion
    // here passes while measuring nothing (found exactly that way — the "no second
    // socket" case was green against a socket this test never created).
    FakeWebSocket.instances = [];
    vi.stubGlobal('WebSocket', FakeWebSocket as unknown as typeof WebSocket);
    vi.useFakeTimers({ shouldAdvanceTime: true });
    said = [];
    useNotificationStore.setState({ notifications: [], soundMutedIds: [] });
    useNotificationStore.setState({
      addNotification: (n) => { said.push(n); originalAddNotification(n); },
    });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('an inactive answer says it ONCE and the socket stops for good', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));

    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'inactive', message: 'Exa is switched off.' });
    ws.serverClose();

    expect(notesToExa()).toHaveLength(1);

    // 60 s: the backoff sequence (1, 2, 4, 8, 15 s) is exhausted several times over.
    await act(async () => { await vi.advanceTimersByTimeAsync(60_000); });

    expect(notesToExa()).toHaveLength(1);
    expect(FakeWebSocket.instances).toHaveLength(1);
  });

  it('a user open lifts the latch — the panel may try the gate again', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();
    ws.emit({ type: 'status', status: 'inactive', message: 'Exa is switched off.' });
    ws.serverClose();
    await act(async () => { await vi.advanceTimersByTimeAsync(5_000); });
    expect(FakeWebSocket.instances).toHaveLength(1);

    // The user reopened the drawer: that is a fresh attempt at the gate, so a new socket
    // is correct here (and the budget refilled with it).
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    expect(FakeWebSocket.instances).toHaveLength(2);
  });
});

describe('AgentPanel — the cold start says what it waits for', () => {
  // ITS OWN harness: a `describe` appended to a file is a SIBLING and inherits none of the
  // block above (the stale-double trap that made a whole block measure nothing).
  beforeEach(() => {
    FakeWebSocket.instances = [];
    vi.stubGlobal('WebSocket', FakeWebSocket as unknown as typeof WebSocket);
    useNotificationStore.setState({ notifications: [] });
    expect(FakeWebSocket.instances).toHaveLength(0);
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('a `connecting` frame puts the sentence up, and the frame that ENDS the wait takes it down', async () => {
    render(<AgentPanel />);
    act(() => window.dispatchEvent(new CustomEvent('open-agent-panel')));
    const ws = FakeWebSocket.instances[0];
    ws.open();

    // Nothing is announced before the runtime says it is starting.
    expect(screen.queryByRole('status')).toBeNull();

    ws.emit({ type: 'status', status: 'connecting' });
    // The SAME sentence the Exa page shows — asserted against the shared policy's own
    // constant, so a copy that drifts from `statusNote` fails here rather than in review.
    expect(screen.getByRole('status').textContent).toContain(STARTING_NOTE);

    ws.emit({ type: 'status', status: 'ready', sessionId: 's1' });
    expect(screen.queryByRole('status')).toBeNull();
  });
});
