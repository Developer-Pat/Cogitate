/**
 * useChatLayout — the chat's composite layout controls (2026-12-21, the user's ask).
 *
 * "Toggle both panels" is one toggle for the pair: hides both when both are visible,
 * shows both otherwise. "Full screen" hides both panels and enters the browser's full
 * screen mode; leaving it — the control again or Escape — restores the panels as they
 * were. jsdom has no Fullscreen API: the two methods and `document.fullscreenElement`
 * are defined on the objects for the duration of each test.
 */
import { describe, it, expect, vi, afterEach } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { useChatLayout } from '../useChatLayout'
import { useUIStore } from '@/stores/uiStore'

function stubFullscreen() {
  let element: Element | null = null
  const requestFullscreen = vi.fn(() => {
    element = document.documentElement
    document.dispatchEvent(new Event('fullscreenchange'))
    return Promise.resolve()
  })
  const exitFullscreen = vi.fn(() => {
    element = null
    document.dispatchEvent(new Event('fullscreenchange'))
    return Promise.resolve()
  })
  Object.defineProperty(document.documentElement, 'requestFullscreen', {
    configurable: true,
    value: requestFullscreen,
  })
  Object.defineProperty(document, 'exitFullscreen', { configurable: true, value: exitFullscreen })
  Object.defineProperty(document, 'fullscreenElement', {
    configurable: true,
    get: () => element,
  })
  return {
    requestFullscreen,
    exitFullscreen,
    // what Escape does: the browser leaves full screen and fires the event
    leaveFullscreenByBrowser: () => {
      element = null
      document.dispatchEvent(new Event('fullscreenchange'))
    },
    setFullscreenElement: (el: Element | null) => {
      element = el
    },
  }
}

afterEach(() => {
  useUIStore.setState({ sidebarCollapsed: false })
  // remove the stubs so nothing leaks into another test file
  delete (document as unknown as { fullscreenElement?: unknown }).fullscreenElement
  delete (document as unknown as { exitFullscreen?: unknown }).exitFullscreen
  delete (document.documentElement as unknown as { requestFullscreen?: unknown }).requestFullscreen
})

describe('useChatLayout — toggleBothPanels', () => {
  it('hides both when both are visible', () => {
    const setRight = vi.fn()
    const { result } = renderHook(() => useChatLayout(true, setRight))

    act(() => result.current.toggleBothPanels())

    expect(useUIStore.getState().sidebarCollapsed).toBe(true)
    expect(setRight).toHaveBeenCalledWith(false)
  })

  it('shows both when only the right panel is visible', () => {
    const setRight = vi.fn()
    useUIStore.setState({ sidebarCollapsed: true })
    const { result } = renderHook(() => useChatLayout(true, setRight))

    act(() => result.current.toggleBothPanels())

    expect(useUIStore.getState().sidebarCollapsed).toBe(false)
    expect(setRight).toHaveBeenCalledWith(true)
  })

  it('shows both when only the navigation is visible', () => {
    const setRight = vi.fn()
    const { result } = renderHook(() => useChatLayout(false, setRight))

    act(() => result.current.toggleBothPanels())

    expect(useUIStore.getState().sidebarCollapsed).toBe(false)
    expect(setRight).toHaveBeenCalledWith(true)
  })
})

describe('useChatLayout — toggleFullScreen', () => {
  it('hides both panels and asks the browser for full screen', async () => {
    const fs = stubFullscreen()
    const setRight = vi.fn()
    const { result } = renderHook(() => useChatLayout(true, setRight))

    await act(async () => {
      await result.current.toggleFullScreen()
    })

    expect(fs.requestFullscreen).toHaveBeenCalledTimes(1)
    expect(useUIStore.getState().sidebarCollapsed).toBe(true)
    expect(setRight).toHaveBeenCalledWith(false)
    expect(result.current.fullScreen).toBe(true)
  })

  it('the control again exits and restores the panels as they were', async () => {
    const fs = stubFullscreen()
    const setRight = vi.fn()
    const { result } = renderHook(() => useChatLayout(true, setRight))

    await act(async () => {
      await result.current.toggleFullScreen()
    })
    expect(result.current.fullScreen).toBe(true)

    await act(async () => {
      await result.current.toggleFullScreen()
    })

    expect(fs.exitFullscreen).toHaveBeenCalledTimes(1)
    expect(result.current.fullScreen).toBe(false)
    expect(useUIStore.getState().sidebarCollapsed).toBe(false)
    expect(setRight).toHaveBeenLastCalledWith(true)
  })

  it('Escape (the browser leaving full screen) restores the panels too', async () => {
    const fs = stubFullscreen()
    const setRight = vi.fn()
    useUIStore.setState({ sidebarCollapsed: false })
    const { result } = renderHook(() => useChatLayout(false, setRight))

    await act(async () => {
      await result.current.toggleFullScreen()
    })
    expect(useUIStore.getState().sidebarCollapsed).toBe(true)

    act(() => {
      fs.leaveFullscreenByBrowser()
    })

    expect(result.current.fullScreen).toBe(false)
    expect(useUIStore.getState().sidebarCollapsed).toBe(false)
    expect(setRight).toHaveBeenLastCalledWith(false)
  })

  it('puts the panels back when the browser refuses full screen', async () => {
    stubFullscreen()
    Object.defineProperty(document.documentElement, 'requestFullscreen', {
      configurable: true,
      value: vi.fn(() => Promise.reject(new Error('denied'))),
    })
    const setRight = vi.fn()
    const { result } = renderHook(() => useChatLayout(true, setRight))

    await act(async () => {
      await result.current.toggleFullScreen()
    })

    expect(result.current.fullScreen).toBe(false)
    expect(useUIStore.getState().sidebarCollapsed).toBe(false)
    expect(setRight).toHaveBeenLastCalledWith(true)
  })
})
