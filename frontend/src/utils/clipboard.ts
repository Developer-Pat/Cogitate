/**
 * COPY TEXT — and it works on a plain-HTTP LAN origin too.
 *
 * `navigator.clipboard` exists only in a SECURE CONTEXT (`https:` or `localhost`). On a LAN origin
 * like `http://192.168.0.14:5173` it is `undefined` — the user's report on `express-3`, 2026-12-17:
 * the Message center's View modal Copy button did nothing. Its handler awaited
 * `navigator.clipboard.writeText` inside an EMPTY `catch {}`, so the `TypeError` was swallowed:
 * no copy, no feedback. Four sites already carried their own hidden-textarea +
 * `document.execCommand('copy')` fallback; this is that fallback, one home, and `copyText`
 * answers `false` instead of throwing so EVERY caller can show a state.
 *
 * Order: the Clipboard API when the browser exposes it, else (or on a rejected write) the legacy
 * path. The legacy path runs SYNCHRONOUSLY inside the caller's click handler so the browser still
 * counts it as a user gesture.
 */

export async function copyText(text: string): Promise<boolean> {
  if (typeof navigator !== 'undefined' && navigator.clipboard) {
    try {
      await navigator.clipboard.writeText(text)
      return true
    } catch {
      // permission refused or the write rejected — fall through to the legacy path
    }
  }
  return copyTextLegacy(text)
}

/** The pre-Clipboard-API path: a hidden, read-only textarea + `document.execCommand('copy')`. */
export function copyTextLegacy(text: string): boolean {
  if (typeof document === 'undefined' || typeof document.execCommand !== 'function') return false
  let ta: HTMLTextAreaElement | null = null
  try {
    ta = document.createElement('textarea')
    ta.value = text
    ta.setAttribute('readonly', '')
    ta.style.position = 'fixed'
    ta.style.top = '0'
    ta.style.left = '-9999px'
    document.body.appendChild(ta)
    ta.select()
    const ok = document.execCommand('copy')
    return ok
  } catch {
    return false
  } finally {
    if (ta && ta.parentNode) ta.parentNode.removeChild(ta)
  }
}
