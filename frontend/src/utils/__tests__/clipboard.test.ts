import { describe, it, expect, vi, afterEach } from 'vitest'

import { copyText, copyTextLegacy } from '../clipboard'

/**
 * THE PLAIN-HTTP LAN ORIGIN (2026-12-17, C2): `navigator.clipboard` is undefined outside a secure
 * context, so a Copy button that awaited it inside an empty catch did nothing at all. The helper
 * uses the Clipboard API when it exists, falls back to the textarea + execCommand path, and
 * answers FALSE on failure so the caller can say so.
 */

function withClipboard(writeText: (() => Promise<void>) | undefined) {
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: writeText ? { writeText } : undefined,
  })
}

function withExecCommand(impl: (() => boolean) | undefined) {
  Object.defineProperty(document, 'execCommand', {
    configurable: true,
    value: impl,
  })
}

describe('copyText', () => {
  afterEach(() => {
    // restore the jsdom defaults
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: undefined })
    Object.defineProperty(document, 'execCommand', { configurable: true, value: undefined })
    vi.restoreAllMocks()
  })

  it('uses the Clipboard API on a secure context', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    withClipboard(writeText)
    withExecCommand(vi.fn(() => false))

    expect(await copyText('hello')).toBe(true)
    expect(writeText).toHaveBeenCalledWith('hello')
  })

  it('falls back to execCommand when navigator.clipboard is undefined (LAN HTTP)', async () => {
    withClipboard(undefined)
    const exec = vi.fn(() => true)
    withExecCommand(exec)
    const before = document.body.children.length

    expect(await copyText('lan copy')).toBe(true)
    expect(exec).toHaveBeenCalledWith('copy')
    // the temporary textarea is cleaned up
    expect(document.body.children.length).toBe(before)
  })

  it('falls back when the Clipboard API rejects (permission denied)', async () => {
    withClipboard(vi.fn().mockRejectedValue(new Error('denied')))
    const exec = vi.fn(() => true)
    withExecCommand(exec)

    expect(await copyText('x')).toBe(true)
    expect(exec).toHaveBeenCalled()
  })

  it('answers FALSE when nothing could copy — the caller can say so', async () => {
    withClipboard(undefined)
    withExecCommand(vi.fn(() => false))
    expect(await copyText('nope')).toBe(false)

    withExecCommand(undefined)
    expect(copyTextLegacy('nope')).toBe(false)
  })
})
