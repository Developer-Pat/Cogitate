import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, within } from '@/test/test-utils'
import ToolsTable from '../ToolsTable'
import type { Tool } from '@/types/tools'

function makeTool(overrides: Partial<Tool> = {}): Tool {
  return {
    id: 'tool-1',
    name: 'Add Note',
    slug: 'add-note',
    description: 'Write a note',
    version: '1.0.0',
    category_id: null,
    provider: null,
    type: 'builtin',
    config_schema: {},
    endpoint: null,
    timeout_ms: 30000,
    requires_auth: false,
    icon: null,
    color: null,
    tags: null,
    is_active: true,
    is_builtin: false,
    capability: null,
    usage_count: 0,
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
    ...overrides,
  }
}

function rowNames(container: HTMLElement): string[] {
  return Array.from(container.querySelectorAll('tbody tr')).map(
    (tr) => tr.querySelector('.font-medium')?.textContent?.trim() ?? ''
  )
}

function renderTable(tools: Tool[]) {
  return render(
    <ToolsTable
      tools={tools}
      onDuplicate={vi.fn()}
      onDelete={vi.fn().mockResolvedValue(undefined)}
    />
  )
}

describe('ToolsTable — the tag filter', () => {
  it('filters the rows when a tag is ticked', () => {
    const { container } = renderTable([
      makeTool({ id: 'a', name: 'Alpha', tags: ['op:read'] }),
      makeTool({ id: 'b', name: 'Beta', tags: ['op:write'] }),
      makeTool({ id: 'c', name: 'Gamma', tags: ['op:read'] }),
    ])

    expect(rowNames(container)).toEqual(['Alpha', 'Beta', 'Gamma'])

    // The tag dropdown is the only w-64 list; 'op:read' is the first known tag.
    const tagList = container.querySelector('ul.w-64') as HTMLElement
    fireEvent.click(within(tagList).getAllByRole('checkbox')[0])

    expect(rowNames(container)).toEqual(['Alpha', 'Gamma'])
  })
})

describe('ToolsTable — the Capability sort', () => {
  const tools = [
    makeTool({ id: 'a', name: 'Alpha', capability: 'zz-write' }),
    makeTool({ id: 'b', name: 'Beta', capability: 'aa-read' }),
  ]

  it('orders by capability, not by name', () => {
    const { container } = renderTable(tools)

    expect(rowNames(container)).toEqual(['Alpha', 'Beta'])

    fireEvent.click(screen.getByRole('button', { name: /Capability/ }))

    expect(rowNames(container)).toEqual(['Beta', 'Alpha'])
  })

  it('reverses on the second press', () => {
    const { container } = renderTable(tools)
    const button = screen.getByRole('button', { name: /Capability/ })

    fireEvent.click(button)
    fireEvent.click(button)

    expect(rowNames(container)).toEqual(['Alpha', 'Beta'])
  })
})

describe('ToolsTable — selection', () => {
  it('never selects a built-in with select-all', () => {
    const onSelectionChange = vi.fn()
    const { container } = render(
      <ToolsTable
        tools={[
          makeTool({ id: 'a', name: 'Alpha' }),
          makeTool({ id: 'b', name: 'Built-in', is_builtin: true }),
        ]}
        selectedToolIds={new Set()}
        onSelectionChange={onSelectionChange}
        onDuplicate={vi.fn()}
        onDelete={vi.fn().mockResolvedValue(undefined)}
      />
    )

    // The header's checkbox is the only one in thead; the filter dropdowns carry hidden ones.
    fireEvent.click(container.querySelector('thead input[type="checkbox"]') as HTMLInputElement)

    expect(onSelectionChange).toHaveBeenCalledTimes(1)
    expect(Array.from(onSelectionChange.mock.calls[0][0])).toEqual(['a'])
  })
})
