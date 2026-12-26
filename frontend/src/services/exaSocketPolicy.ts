/**
 * The socket policy the Exa surfaces share.
 *
 * WHY THIS EXISTS (2026-11-19, the user's "loop of messaging" report): the
 * backend answers a switched-off Exa with `{type:'status', status:'inactive'}`
 * and then CLOSES the socket. A reconnect-on-close handler therefore talks to a
 * gate that will refuse it every time — one sentence became a toast per attempt,
 * and because `onopen` reset the backoff counter the attempts came every second.
 *
 * The rule this module pins:
 *   - `inactive` is a STATE, not a blip. The socket stops for good; the surface
 *     renders the state (banner / card) and may say it once.
 *   - the backoff counter resets only when the server says `ready`. A socket
 *     that opens and immediately dies must still back off.
 */

/** How long a surface waits before the next reconnect attempt. */
export function backoffDelay(attempt: number, capMs = 30000): number {
  return Math.min(capMs, 1000 * 2 ** attempt)
}

/**
 * Whether a closed socket should be reopened.
 *
 * `disposed` — the component unmounted (or the effect re-ran).
 * `inactive` — the server's last word was `inactive`; it will say the same
 * again, so a reconnect is pure noise.
 * `unrunnable` — the server's last word was `unrunnable` (Exa is active but the
 * box cannot run its runtime: the probe says so). The same state a reconnect
 * would get again — and the retry it caused was measured as a spawn every few
 * seconds for ~80 s on a box without the runtime.
 */
export function shouldReconnectOnClose(facts: {
  disposed: boolean
  inactive: boolean
  unrunnable?: boolean
}): boolean {
  return !facts.disposed && !facts.inactive && !facts.unrunnable
}

/**
 * THE COLD START'S SENTENCE (2026-12-12, measured on the install target): a cold
 * `hermes acp` answers `session/new` in **34.7 s** — 62 plugins plus the auto-started
 * gateway — and a surface showed a disabled input with nothing saying why. The router
 * already sends `status: connecting` at the spawn, so all that was missing is the words.
 *
 * Every other status maps to null on purpose: the note is about the WAIT, and the frame
 * that ends the wait is the one that must take it down.
 */
export const STARTING_NOTE = 'Starting Exa’s runtime — a first run can take half a minute.'

/** frame → the note a surface shows for it (null: no note). */
export function statusNote(status: string | null | undefined): string | null {
  return status === 'connecting' ? STARTING_NOTE : null
}
