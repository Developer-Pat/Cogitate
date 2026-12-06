import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@/test/test-utils'
import WorkflowTemplateTableFilters from '../WorkflowTemplateTableFilters'

function renderBar(overrides: Partial<React.ComponentProps<typeof WorkflowTemplateTableFilters>> = {}) {
  const onFilterTagsChange = overrides.onFilterTagsChange ?? vi.fn()
  const utils = render(
    <WorkflowTemplateTableFilters
      searchQuery=""
      categories={['research']}
      types={['simple']}
      tags={['agent', 'research']}
      filterTags={['agent']}
      filterCategory=""
      filterType=""
      onSearch={vi.fn()}
      onCategoryFilter={vi.fn()}
      onTypeFilter={vi.fn()}
      onFilterTagsChange={onFilterTagsChange}
      onClear={vi.fn()}
      hasActiveFilters
      {...overrides}
    />
  )
  return { ...utils, onFilterTagsChange }
}

describe('WorkflowTemplateTableFilters', () => {
  it('names the search box and the three selects', () => {
    renderBar()
    expect(screen.getByRole('textbox', { name: 'Search templates' })).toBeTruthy()
    expect(screen.getByRole('combobox', { name: 'Filter by category' })).toBeTruthy()
    expect(screen.getByRole('combobox', { name: 'Filter by type' })).toBeTruthy()
    expect(screen.getByRole('combobox', { name: 'Add a tag filter' })).toBeTruthy()
  })

  it('gives every select a tip as well as a name', () => {
    renderBar()
    for (const name of ['Filter by category', 'Filter by type', 'Add a tag filter']) {
      const select = screen.getByRole('combobox', { name })
      expect(select.getAttribute('data-tip')).toBe(name)
      expect(select.className).toContain('tooltip')
    }
  })

  it('names the active-tag remove buttons and removes the right tag', () => {
    const { onFilterTagsChange } = renderBar()
    const remove = screen.getByRole('button', { name: 'Remove agent filter' })
    expect(remove.getAttribute('data-tip')).toBe('Remove agent filter')
    fireEvent.click(remove)
    expect(onFilterTagsChange).toHaveBeenCalledWith([])
  })

  it('removes only the pressed tag when several are active', () => {
    const { onFilterTagsChange } = renderBar({ filterTags: ['agent', 'research'] })
    fireEvent.click(screen.getByRole('button', { name: 'Remove research filter' }))
    expect(onFilterTagsChange).toHaveBeenCalledWith(['agent'])
  })
})
