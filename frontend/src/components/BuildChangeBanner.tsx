import { useState, useEffect, useCallback, useRef } from 'react'
import { entryFromDocument, fetchServedEntry } from '@/utils/buildMode'

/**
 * BuildChangeBanner — THE ASLEEP-TAB NET for the frontend mode switch (Phase C).
 *
 * Mounted app-wide (App.tsx, beside the notification container): a tab that
 * missed the cross-tab `reload` message — suspended during the switch, or a
 * switch made from the terminal — still has to know a different build is
 * being served. On mount, and whenever the tab is looked at again
 * (visibilitychange back to visible, window focus), it asks the server which
 * entry module it serves and compares it with the entry this page was loaded
 * from. A different entry raises the banner, whose Reload is a plain
 * window.location.reload(): the origin and its storage are unchanged, so the
 * sign-in and the persisted stores survive.
 */
export const BuildChangeBanner: React.FC = () => {
  const [newBuildEntry, setNewBuildEntry] = useState<string | null>(null)
  const dismissedEntry = useRef<string | null>(null)

  const checkBuild = useCallback(async () => {
    const loaded = entryFromDocument(document)
    if (!loaded) return
    const served = await fetchServedEntry()
    if (!served || served === loaded || served === dismissedEntry.current) return
    setNewBuildEntry(served)
  }, [])

  useEffect(() => {
    const checkWhenVisible = () => {
      if (document.visibilityState === 'visible') void checkBuild()
    }
    void checkBuild()
    document.addEventListener('visibilitychange', checkWhenVisible)
    window.addEventListener('focus', checkWhenVisible)
    return () => {
      document.removeEventListener('visibilitychange', checkWhenVisible)
      window.removeEventListener('focus', checkWhenVisible)
    }
  }, [checkBuild])

  const dismiss = () => {
    dismissedEntry.current = newBuildEntry
    setNewBuildEntry(null)
  }

  if (!newBuildEntry) return null

  return (
    <div className="fixed bottom-4 right-4 z-50" style={{ maxWidth: 'var(--content-measure)' }}>
      <div className="alert alert-info shadow-lg">
        <svg xmlns="http://www.w3.org/2000/svg" className="stroke-current shrink-0 h-6 w-6" fill="none" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <div>
          <h3 className="font-bold">New Build Available!</h3>
          <div className="text-xs">
            A different build is now being served. Reload to pick it up.
          </div>
        </div>
        <div className="flex gap-2">
          <button className="btn btn-sm btn-ghost" onClick={dismiss}>
            Later
          </button>
          <button className="btn btn-sm btn-primary" onClick={() => window.location.reload()}>
            Reload
          </button>
        </div>
      </div>
    </div>
  )
}

export default BuildChangeBanner
