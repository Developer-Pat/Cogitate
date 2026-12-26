/**
 * useChatLayout — the two composite layout controls the chat's layout flyout offers
 * beside the single-panel toggles (2026-12-21, the user's ask):
 *
 * - `toggleBothPanels` — one toggle for the pair: hides BOTH panels when both are
 *   visible (a full-width chat), shows both when either is hidden.
 * - `toggleFullScreen` — hides both panels and puts the browser into full screen
 *   mode; leaving full screen (the control again, Escape, or the browser's own
 *   exit) restores the panels as they were when it began.
 *
 * The page owns both panel states — the right panel is page-local, the navigation
 * rail lives in `uiStore` — so the hook is handed the right panel's state and setter
 * and reads the rail from the store.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { useUIStore } from '@/stores/uiStore'

export interface ChatLayoutControls {
  /** True while the browser is in full screen mode (by this control). */
  fullScreen: boolean
  toggleBothPanels: () => void
  toggleFullScreen: () => void
}

export function useChatLayout(
  rightOpen: boolean,
  setRightOpen: (open: boolean) => void,
): ChatLayoutControls {
  const sidebarCollapsed = useUIStore((state) => state.sidebarCollapsed)
  const setSidebarCollapsed = useUIStore((state) => state.setSidebarCollapsed)
  const [fullScreen, setFullScreen] = useState(false)
  // The panels as they were when Full screen hid them — restored on exit.
  const restoreRef = useRef<{ left: boolean; right: boolean } | null>(null)

  // Follow the browser, not only our own call: Escape and the browser's chrome
  // leave full screen without going through this hook.
  useEffect(() => {
    const onChange = () => {
      const active = !!document.fullscreenElement
      setFullScreen(active)
      if (!active && restoreRef.current) {
        const { left, right } = restoreRef.current
        restoreRef.current = null
        setSidebarCollapsed(!left)
        setRightOpen(right)
      }
    }
    document.addEventListener('fullscreenchange', onChange)
    return () => document.removeEventListener('fullscreenchange', onChange)
  }, [setSidebarCollapsed, setRightOpen])

  const toggleBothPanels = useCallback(() => {
    const leftOpen = !sidebarCollapsed
    const bothOpen = leftOpen && rightOpen
    setSidebarCollapsed(bothOpen)
    setRightOpen(!bothOpen)
  }, [sidebarCollapsed, rightOpen, setSidebarCollapsed, setRightOpen])

  const toggleFullScreen = useCallback(async () => {
    if (document.fullscreenElement) {
      try {
        await document.exitFullscreen()
      } catch {
        // the browser refused to exit — fullscreenchange still reports the truth
      }
      return
    }
    const restore = { left: !sidebarCollapsed, right: rightOpen }
    restoreRef.current = restore
    setSidebarCollapsed(true)
    setRightOpen(false)
    try {
      await document.documentElement.requestFullscreen()
    } catch {
      // refused (no user gesture, or inside a frame): put the panels back
      restoreRef.current = null
      setSidebarCollapsed(!restore.left)
      setRightOpen(restore.right)
    }
  }, [sidebarCollapsed, rightOpen, setSidebarCollapsed, setRightOpen])

  return { fullScreen, toggleBothPanels, toggleFullScreen }
}
