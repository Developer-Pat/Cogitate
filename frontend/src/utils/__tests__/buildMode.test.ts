/**
 * The build/mode pure functions — the badge's copy and the served-entry
 * comparison the mode switch's poll AND CacheBuster's asleep-tab net share.
 */
import { describe, it, expect, vi, afterEach } from 'vitest'
import { entryFromHtml, entryFromDocument, fetchServedEntry, buildModeInfo } from '../buildMode'

const DEV_HTML = `<html><head><script type="module" src="/src/main.tsx"></script></head></html>`
const PROD_HTML = `<html><head><script type="module" crossorigin src="/assets/index.abc.js"></script></head></html>`

describe('buildMode helpers', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('the badge names the build', () => {
    expect(buildModeInfo(true).label).toBe('DEV')
    expect(buildModeInfo(false).label).toBe('PROD')
  })

  it('reads the entry module from served html', () => {
    expect(entryFromHtml(DEV_HTML)).toBe('/src/main.tsx')
    expect(entryFromHtml(PROD_HTML)).toBe('/assets/index.abc.js')
    expect(entryFromHtml('<html><body>oops</body></html>')).toBeNull()
  })

  it('reads the entry module from the loaded document', () => {
    const doc = new DOMParser().parseFromString(DEV_HTML, 'text/html')
    expect(entryFromDocument(doc)).toBe('/src/main.tsx')
  })

  it('fetchServedEntry asks for the served page uncached and returns its entry', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, text: async () => PROD_HTML })
    vi.stubGlobal('fetch', fetchMock)

    await expect(fetchServedEntry()).resolves.toBe('/assets/index.abc.js')
    expect(fetchMock).toHaveBeenCalledWith('/', { cache: 'no-store' })
  })

  it('fetchServedEntry claims nothing when the server cannot be read', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('down')))
    await expect(fetchServedEntry()).resolves.toBeNull()

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, text: async () => PROD_HTML }))
    await expect(fetchServedEntry()).resolves.toBeNull()

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, text: async () => '<html></html>' }))
    await expect(fetchServedEntry()).resolves.toBeNull()
  })
})
