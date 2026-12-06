import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@/test/test-utils'
import WorkflowTablePagination from '../WorkflowTablePagination'

function renderFooter(props: Partial<React.ComponentProps<typeof WorkflowTablePagination>> = {}) {
  const onPageChange = props.onPageChange ?? vi.fn()
  const onPageSizeChange = props.onPageSizeChange ?? vi.fn()
  const utils = render(
    <WorkflowTablePagination
      currentPage={2}
      pageSize={25}
      totalItems={60}
      onPageChange={onPageChange}
      onPageSizeChange={onPageSizeChange}
      {...props}
    />
  )
  return { ...utils, onPageChange, onPageSizeChange }
}

describe('WorkflowTablePagination', () => {
  it('names the arrows and the page buttons', () => {
    renderFooter()
    expect(screen.getByRole('button', { name: 'Previous page' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Next page' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Page 1' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Page 3' })).toBeTruthy()
  })

  it('marks the active page with aria-current', () => {
    renderFooter()
    expect(screen.getByRole('button', { name: 'Page 2' }).getAttribute('aria-current')).toBe('page')
    expect(screen.getByRole('button', { name: 'Page 1' }).getAttribute('aria-current')).toBeNull()
  })

  it('labels the page-size select', () => {
    renderFooter()
    expect(screen.getByRole('combobox', { name: 'Rows per page' })).toBeTruthy()
  })

  it('carries a tip on the arrows, including while disabled', () => {
    renderFooter({ currentPage: 1 })
    const previous = screen.getByRole('button', { name: 'Previous page' })
    expect((previous as HTMLButtonElement).disabled).toBe(true)
    // The tip sits on the wrapper, so it still fires when the button itself cannot take hover.
    expect(previous.parentElement?.getAttribute('data-tip')).toBe('Previous page')
    expect(previous.parentElement?.className).toContain('tooltip')
  })

  it('pages on the numbers and the arrows', () => {
    const pages: number[] = []
    renderFooter({ onPageChange: (page) => { pages.push(page) } })
    fireEvent.click(screen.getByRole('button', { name: 'Page 3' }))
    fireEvent.click(screen.getByRole('button', { name: 'Previous page' }))
    expect(pages).toEqual([3, 1])
  })
})
