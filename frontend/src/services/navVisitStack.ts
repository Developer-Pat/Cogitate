/**
 * navVisitStack — the ORDERED list of pages visited in this tab, with a cursor.
 *
 * navHistory (beside this file) is a FREQUENCY aggregate — most-used first, a repeat raises a
 * count — and cannot answer "where was I just now". A back/forward control needs the other
 * shape: the pages in the order they were visited, and a cursor that walks them like a
 * browser's history.
 *
 * The stack is fed by the shell's location watcher (`NavVisitRecorder`), so it sees every
 * in-place navigation — a sidebar link, a command from the box, a row, a page's own link — not
 * only the box's commands. It lives in sessionStorage, not localStorage: a history belongs to
 * THE TAB (a second tab walks its own visits), and sessionStorage survives a reload of this tab
 * while staying isolated from the others.
 *
 * A convenience, never a source of truth: an absent or corrupt store degrades to "no history",
 * never to an exception in the shell.
 */

export interface VisitEntry {
  /** Path with any query, e.g. '/logs' or '/settings?tab=appearance'. */
  to: string
  /** The page's human name, when the recorder could name it. */
  label?: string
}

export interface VisitStackState {
  /** Oldest first, in visit order. */
  entries: VisitEntry[]
  /** Index into `entries` of the page on screen; -1 when the stack is empty. */
  cursor: number
  canBack: boolean
  canNext: boolean
  /** The entry the Back arrow would move to, or null at the start. */
  backTo: VisitEntry | null
  /** The entry the Next arrow would move to, or null at the end. */
  nextTo: VisitEntry | null
}

const KEY = 'cog-nav-visits'
/** Bounded, like the shortcut list: a back/forward control, not a log. */
const MAX_KEPT = 100

interface Stored {
  entries: VisitEntry[]
  cursor: number
}

function isEntry(e: unknown): e is VisitEntry {
  return !!e && typeof e === 'object' && typeof (e as VisitEntry).to === 'string'
}

function read(): Stored {
  try {
    const raw = sessionStorage.getItem(KEY)
    if (!raw) return { entries: [], cursor: -1 }
    const parsed: unknown = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object') return { entries: [], cursor: -1 }
    const rawEntries = (parsed as Stored).entries
    if (!Array.isArray(rawEntries)) return { entries: [], cursor: -1 }
    const entries = rawEntries.filter(isEntry)
    let cursor = (parsed as Stored).cursor
    if (typeof cursor !== 'number' || !Number.isInteger(cursor) || cursor >= entries.length) {
      cursor = entries.length - 1
    }
    if (cursor < -1) cursor = -1
    return { entries, cursor }
  } catch {
    return { entries: [], cursor: -1 }
  }
}

function write(s: Stored): void {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(s))
  } catch {
    // a private-mode quota error must not break the navigation
  }
}

const listeners = new Set<() => void>()

function notify(): void {
  for (const l of [...listeners]) l()
}

/** Re-read the stack when it changes — the box's arrows render from this. */
export function subscribeVisitStack(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** Snapshot for the UI: the entries, the cursor, and what the two arrows would do. */
export function visitStack(): VisitStackState {
  const { entries, cursor } = read()
  const backTo = cursor > 0 ? entries[cursor - 1] : null
  const nextTo = cursor >= 0 && cursor < entries.length - 1 ? entries[cursor + 1] : null
  return { entries, cursor, canBack: backTo !== null, canNext: nextTo !== null, backTo, nextTo }
}

/**
 * Record an arrival at `to` from an ordinary navigation (link, command, row, load).
 *
 * Arriving at the page already on the cursor is a no-op (a reload, or the arrival of a move
 * this module already made); any other arrival APPENDS and drops whatever lay ahead of the
 * cursor — the history control's rule: going somewhere new discards the forward branch.
 *
 * The arrow's own move does not double-record: `stepVisitBack` moves the cursor first, and the
 * navigation's arrival then matches the entry already on it.
 */
export function recordVisit(to: string, label?: string): void {
  if (!to) return
  const s = read()
  const cur = s.entries[s.cursor]
  if (cur && cur.to === to) {
    if (label && cur.label !== label) {
      cur.label = label
      write(s)
      notify()
    }
    return
  }
  const entries = s.entries.slice(0, s.cursor + 1)
  entries.push(label ? { to, label } : { to })
  let cursor = entries.length - 1
  if (entries.length > MAX_KEPT) {
    entries.splice(0, entries.length - MAX_KEPT)
    cursor = entries.length - 1
  }
  write({ entries, cursor })
  notify()
}

/**
 * Record an arrival caused by the BROWSER's own back/forward (a popstate), not a fresh visit.
 *
 * The browser moved through history; the cursor follows when the destination is the adjacent
 * entry. When it is not (history from before the app, or a branch the stack never saw), treat
 * it as a fresh visit — the honest fallback rather than a guess at where the cursor should sit.
 */
export function recordHistoryMove(to: string, label?: string): void {
  if (!to) return
  const s = read()
  if (s.entries[s.cursor]?.to === to) return
  if (s.cursor > 0 && s.entries[s.cursor - 1].to === to) {
    s.cursor -= 1
    write(s)
    notify()
    return
  }
  if (s.cursor + 1 < s.entries.length && s.entries[s.cursor + 1].to === to) {
    s.cursor += 1
    write(s)
    notify()
    return
  }
  recordVisit(to, label)
}

/**
 * Record a REPLACE navigation (the browser entry is overwritten, not pushed): the page on the
 * cursor becomes the new destination — no back step is added, because the reader did not move
 * in history.
 */
export function recordReplacedVisit(to: string, label?: string): void {
  if (!to) return
  const s = read()
  if (s.cursor < 0 || !s.entries[s.cursor]) {
    recordVisit(to, label)
    return
  }
  const cur = s.entries[s.cursor]
  if (cur.to === to) return
  s.entries[s.cursor] = label ? { to, label } : { to }
  write(s)
  notify()
}

/** Step one entry back; returns the entry to navigate to, or null at the start. */
export function stepVisitBack(): VisitEntry | null {
  const s = read()
  if (s.cursor <= 0) return null
  s.cursor -= 1
  write(s)
  notify()
  return s.entries[s.cursor]
}

/** Step one entry forward; returns the entry to navigate to, or null at the end. */
export function stepVisitNext(): VisitEntry | null {
  const s = read()
  if (s.cursor < 0 || s.cursor >= s.entries.length - 1) return null
  s.cursor += 1
  write(s)
  notify()
  return s.entries[s.cursor]
}

/** Wipe the visited stack — for tests and for a future reset control; never called automatically. */
export function clearVisitStack(): void {
  try {
    sessionStorage.removeItem(KEY)
  } catch {
    // nothing to do
  }
  notify()
}
