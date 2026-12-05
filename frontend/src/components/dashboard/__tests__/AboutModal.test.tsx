// THE ABOUT BOX: the app had none, so the header's version was the only statement of what
// this thing is. This pins the box's content and — the easter egg itself — that the four
// wallpapers ship with it, each opening the full 2560×1600 file in a new tab.
import { describe, it, expect, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import AboutModal from '../AboutModal'

describe('the About dialog', () => {
  it('names the app, its version and its licence', () => {
    render(<AboutModal version="0.1.4" onClose={vi.fn()} />)

    expect(screen.getByRole('heading', { name: 'Cogitate™' })).toBeInTheDocument()
    expect(screen.getByText('Training the AI mind by narrowing it.')).toBeInTheDocument()
    expect(screen.getByText(/v0\.1\.4/)).toBeInTheDocument()
    expect(screen.getByText(/GPL-2\.0/)).toBeInTheDocument()
  })

  it('offers every wallpaper as a link to the full-size file in a new tab', () => {
    render(<AboutModal version="0.1.4" onClose={vi.fn()} />)

    const links = screen.getAllByRole('link')
    expect(links.map((link) => link.getAttribute('href'))).toEqual([
      '/wallpapers/emblem-slate.webp',
      '/wallpapers/emblem-glow.webp',
      '/wallpapers/emblem-pendant.webp',
      '/wallpapers/emblem-night.webp',
    ])
    for (const link of links) {
      expect(link).toHaveAttribute('target', '_blank')
      expect(within(link).getByRole('img')).toHaveAttribute('src', link.getAttribute('href'))
    }
  })

  it('closes from its own control', async () => {
    const onClose = vi.fn()
    render(<AboutModal version="0.1.4" onClose={onClose} />)

    await userEvent.click(screen.getByRole('button', { name: 'Close' }))

    expect(onClose).toHaveBeenCalledTimes(1)
  })
})
