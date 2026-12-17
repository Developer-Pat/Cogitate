/**
 * FirstRunRedirect — a fresh install lands on the Setup page's EXPRESS tab.
 *
 * The tab is part of the target: landed on bare `/setup` the page opens on Overview and a
 * stranger has to find the Express tab among six tabs (measured on the v0.1.5 express clone).
 * Once a key works or any chat exists, the redirect must never fire.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'

vi.mock('@/services/apiClient', () => ({
  apiClient: { get: vi.fn() },
}))

import { apiClient } from '@/services/apiClient'
import FirstRunRedirect from '../FirstRunRedirect'

const FLAG = 'cogitate_setup_redirect_checked'

const LocationProbe = () => {
  const loc = useLocation()
  return <span data-testid="loc">{loc.pathname + loc.search}</span>
}

const renderAt = (path: string) =>
  render(
    <MemoryRouter initialEntries={[path]}>
      <LocationProbe />
      <FirstRunRedirect />
      <Routes>
        <Route path="*" element={<div>home</div>} />
      </Routes>
    </MemoryRouter>
  )

const landedAt = () => screen.getByTestId('loc').textContent ?? ''

describe('FirstRunRedirect', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    window.localStorage.clear()
  })

  it('a keyless install with no chats lands on the EXPRESS tab', async () => {
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url.includes('/providers/managed/keys')) return { data: { providers: [{ has_key: false }] } } as never
      if (url.includes('/sessions')) return { data: { sessions: [] } } as never
      return { data: {} } as never
    })

    renderAt('/')

    await waitFor(() => expect(landedAt()).toBe('/setup?tab=express'))
    expect(window.localStorage.getItem(FLAG)).toBe('1')
  })

  it('a working key keeps the user on the page they opened', async () => {
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url.includes('/providers/managed/keys')) return { data: { providers: [{ has_key: true }] } } as never
      if (url.includes('/sessions')) return { data: { sessions: [] } } as never
      return { data: {} } as never
    })

    renderAt('/')

    await waitFor(() => expect(window.localStorage.getItem(FLAG)).toBe('1'))
    expect(landedAt()).toBe('/')
  })

  it('an existing chat keeps the user on the page they opened', async () => {
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url.includes('/providers/managed/keys')) return { data: { providers: [] } } as never
      if (url.includes('/sessions')) return { data: { sessions: [{ id: 1 }] } } as never
      return { data: {} } as never
    })

    renderAt('/')

    await waitFor(() => expect(window.localStorage.getItem(FLAG)).toBe('1'))
    expect(landedAt()).toBe('/')
  })
})
