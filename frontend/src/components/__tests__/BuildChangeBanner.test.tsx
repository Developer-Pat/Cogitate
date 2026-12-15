/**
 * BuildChangeBanner — the asleep-tab net for the frontend mode switch
 * (Phase C), mounted app-wide.
 *
 * The load-bearing property: the banner rises when the entry module the
 * server serves differs from the one this page was loaded from, and it
 * re-checks when the tab is looked at again (focus / visibility), because a
 * suspended tab missed the cross-tab reload message. Its Reload is a plain
 * reload — the persisted stores are NOT cleared (that is the Clear Cache path).
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, act } from '@testing-library/react'
import { BuildChangeBanner } from '../BuildChangeBanner'

const DEV_HTML = `<html><head><script type="module" src="/@vite/client"></script><script type="module" src="/src/main.tsx?t=1"></script></head></html>`
const PROD_HTML = `<html><head><script type="module" crossorigin src="/assets/index.abc.js"></script></head></html>`

function setLoadedEntry(src: string) {
  document.querySelectorAll('script[type="module"][src]').forEach((el) => el.remove())
  const script = document.createElement('script')
  script.type = 'module'
  script.setAttribute('src', src)
  document.head.appendChild(script)
}

const servedHtml = (html: string) =>
  vi.fn().mockResolvedValue({ ok: true, text: async () => html })

/** jsdom's location.reload is non-configurable for spyOn — replace location for the test. */
function stubReload(): { reload: ReturnType<typeof vi.fn>; restore: () => void } {
  const original = Object.getOwnPropertyDescriptor(window, 'location')!
  const reload = vi.fn()
  const loc = window.location
  Object.defineProperty(window, 'location', {
    value: {
      origin: loc.origin,
      href: loc.href,
      pathname: loc.pathname,
      search: loc.search,
      hash: loc.hash,
      reload,
    },
    writable: true,
    configurable: true,
  })
  return {
    reload,
    restore: () => Object.defineProperty(window, 'location', original),
  }
}

describe('BuildChangeBanner', () => {
  let fetchMock: ReturnType<typeof vi.fn>
  let restoreLocation: (() => void) | null = null

  beforeEach(() => {
    setLoadedEntry('/@vite/client')
    fetchMock = servedHtml(DEV_HTML)
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    restoreLocation?.()
    restoreLocation = null
    document.querySelectorAll('script[type="module"][src]').forEach((el) => el.remove())
  })

  it('raises the banner when the served entry differs from the loaded one', async () => {
    fetchMock = servedHtml(PROD_HTML)
    vi.stubGlobal('fetch', fetchMock)

    render(<BuildChangeBanner />)

    expect(await screen.findByText('New Build Available!')).toBeTruthy()
  })

  it('stays quiet when the served entry matches the loaded one', async () => {
    render(<BuildChangeBanner />)
    await act(async () => {})

    expect(screen.queryByText('New Build Available!')).toBeNull()
  })

  it('THE ASLEEP-TAB NET: re-checks on focus and raises the banner when the build changed', async () => {
    render(<BuildChangeBanner />)
    await act(async () => {})
    expect(screen.queryByText('New Build Available!')).toBeNull()

    // while the tab was suspended, another build started serving
    fetchMock = servedHtml(PROD_HTML)
    vi.stubGlobal('fetch', fetchMock)
    fireEvent(window, new Event('focus'))

    expect(await screen.findByText('New Build Available!')).toBeTruthy()
  })

  it('Reload is a plain reload — it does not clear the persisted stores', async () => {
    localStorage.setItem('agentProfiles', '{"state":{}}')
    fetchMock = servedHtml(PROD_HTML)
    vi.stubGlobal('fetch', fetchMock)
    const { reload, restore } = stubReload()
    restoreLocation = restore

    render(<BuildChangeBanner />)
    expect(await screen.findByText('New Build Available!')).toBeTruthy()
    fireEvent.click(screen.getByText('Reload'))

    expect(reload).toHaveBeenCalledTimes(1)
    expect(localStorage.getItem('agentProfiles')).toBe('{"state":{}}')
  })

  it('Later dismisses the banner and a re-check for the same build does not re-raise it', async () => {
    fetchMock = servedHtml(PROD_HTML)
    vi.stubGlobal('fetch', fetchMock)

    render(<BuildChangeBanner />)
    expect(await screen.findByText('New Build Available!')).toBeTruthy()
    fireEvent.click(screen.getByText('Later'))
    expect(screen.queryByText('New Build Available!')).toBeNull()

    fireEvent(window, new Event('focus'))
    await act(async () => {})
    expect(screen.queryByText('New Build Available!')).toBeNull()
  })
})
