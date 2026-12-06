import { describe, it, expect, vi } from 'vitest'
import type { ComponentProps } from 'react'
import { render, screen, fireEvent } from '@/test/test-utils'
import SortableTh from '../tables/SortableTh'

function renderTh(props: Partial<ComponentProps<typeof SortableTh>> = {}) {
  const onSort = props.onSort ?? vi.fn()
  const utils = render(
    <table>
      <thead>
        <tr>
          <SortableTh active={false} direction="asc" onSort={onSort} {...props}>
            Name
          </SortableTh>
        </tr>
      </thead>
    </table>
  )
  return { ...utils, onSort }
}

describe('SortableTh', () => {
  it('states aria-sort="none" on an inactive column', () => {
    const { container } = renderTh()
    expect(container.querySelector('th')?.getAttribute('aria-sort')).toBe('none')
  })

  it('announces the direction on the active column', () => {
    const { container, rerender } = renderTh({ active: true, direction: 'asc' })
    expect(container.querySelector('th')?.getAttribute('aria-sort')).toBe('ascending')

    rerender(
      <table>
        <thead>
          <tr>
            <SortableTh active direction="desc" onSort={() => {}}>
              Name
            </SortableTh>
          </tr>
        </thead>
      </table>
    )
    expect(container.querySelector('th')?.getAttribute('aria-sort')).toBe('descending')
  })

  it('draws the idle glyph always, not on hover', () => {
    const { container } = renderTh()
    const glyph = container.querySelector('th button span')
    expect(glyph?.textContent).toBe('↕')
    expect(glyph?.className).toContain('text-readout')
    expect(glyph?.className).not.toContain('opacity-0')
  })

  it('exposes the sort as a real button — the keyboard path', () => {
    renderTh()
    // A <button> takes focus and fires click on Enter/Space; an onClick on <th> does neither.
    const button = screen.getByRole('button', { name: /Name/ })
    expect(button.tagName).toBe('BUTTON')
    expect(button.getAttribute('type')).toBe('button')
  })

  it('calls onSort when pressed', () => {
    const { onSort } = renderTh()
    fireEvent.click(screen.getByRole('button', { name: /Name/ }))
    expect(onSort).toHaveBeenCalledTimes(1)
  })
})
