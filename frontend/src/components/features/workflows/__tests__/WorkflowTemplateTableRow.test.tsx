/**
 * comp 5 / D8 — the row's Edit edits.
 *
 * `WorkflowTemplateTable` passed `onEdit` to every row and the row took it as `_onEdit`, rendering a
 * permanently disabled ✏️ labelled "Edit workflow steps (not yet implemented)". The metadata editor
 * exists and the preview opens it; the row now opens the same one, under a label that does not
 * promise a step editor.
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@/test/test-utils'
import WorkflowTemplateTableRow from '../WorkflowTemplateTableRow'

const TEMPLATE = {
  id: 'rss-monitor',
  name: 'RSS News Monitor',
  description: 'Hourly digest',
  category: 'monitoring',
  version: '1.0.0',
  tags: ['monitor'],
  workflowType: 'monitor',
  updatedAt: '2026-08-10T00:00:00Z',
  metadata: { complexity: 'simple' },
} as never

function renderRow(props: Record<string, unknown> = {}) {
  const onEdit = vi.fn()
  const utils = render(
    <WorkflowTemplateTableRow
      template={TEMPLATE}
      isSelected={false}
      onSelect={vi.fn()}
      onEdit={onEdit}
      onExecute={vi.fn()}
      isLoading={false}
      {...props}
    />
  )
  return { ...utils, onEdit }
}

describe('WorkflowTemplateTableRow — the edit action', () => {
  it('offers an enabled Edit that calls the page handler', () => {
    const { onEdit } = renderRow()

    const edit = screen.getByRole('button', { name: /edit template/i })
    expect((edit as HTMLButtonElement).disabled).toBe(false)

    fireEvent.click(edit)
    expect(onEdit).toHaveBeenCalledTimes(1)
  })

  it('does not promise a step editor', () => {
    renderRow()
    expect(screen.queryByLabelText(/not yet implemented/i)).toBeNull()
  })
})
