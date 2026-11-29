import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@/test/test-utils'
import ToolsTableActions from '../ToolsTableActions'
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

describe('ToolsTableActions — the row menu Delete', () => {
  it('deletes after one confirming press', async () => {
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)
    const onDelete = vi.fn().mockResolvedValue(undefined)

    render(
      <ToolsTableActions
        tool={makeTool()}
        onDuplicate={() => {}}
        onDelete={onDelete}
        isLoading={false}
      />
    )

    fireEvent.click(screen.getByText('Delete'))

    await waitFor(() => expect(onDelete).toHaveBeenCalledWith('tool-1'))
    expect(confirmSpy).toHaveBeenCalledTimes(1)
    confirmSpy.mockRestore()
  })

  it('does nothing when the confirmation is declined', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    const onDelete = vi.fn().mockResolvedValue(undefined)

    render(
      <ToolsTableActions
        tool={makeTool()}
        onDuplicate={() => {}}
        onDelete={onDelete}
        isLoading={false}
      />
    )

    fireEvent.click(screen.getByText('Delete'))

    expect(onDelete).not.toHaveBeenCalled()
  })

  it('refuses a built-in and says why on the control', () => {
    const onDelete = vi.fn().mockResolvedValue(undefined)

    render(
      <ToolsTableActions
        tool={makeTool({ is_builtin: true })}
        onDuplicate={() => {}}
        onDelete={onDelete}
        isLoading={false}
      />
    )

    const button = screen.getByText('Delete').closest('button') as HTMLButtonElement
    expect(button).toBeDisabled()
    expect(button.closest('[data-tip]')?.getAttribute('data-tip')).toBe(
      'Built-in tools cannot be deleted'
    )
  })
})
