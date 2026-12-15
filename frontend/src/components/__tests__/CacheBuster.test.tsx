/**
 * CacheBuster — the version banner and the Clear Cache button.
 */
import { describe, it, expect, vi, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { CacheBuster } from '../CacheBuster'

describe('CacheBuster', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('raises the version banner for a new deployment', async () => {
    localStorage.setItem('app_version', '0.0.1')

    render(<CacheBuster />)

    expect(await screen.findByText('New Version Available!')).toBeTruthy()
  })

  it('stays quiet when the stored version matches the build', async () => {
    localStorage.setItem('app_version', 'dev')

    render(<CacheBuster />)

    expect(screen.queryByText('New Version Available!')).toBeNull()
  })

  it('Later dismisses the banner and records the current version', async () => {
    localStorage.setItem('app_version', '0.0.1')

    render(<CacheBuster />)
    expect(await screen.findByText('New Version Available!')).toBeTruthy()
    fireEvent.click(screen.getByText('Later'))

    expect(screen.queryByText('New Version Available!')).toBeNull()
    expect(localStorage.getItem('app_version')).toBe('dev')
  })
})
