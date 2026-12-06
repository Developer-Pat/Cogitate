import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@/test/test-utils'
import WorkflowPreview from '../WorkflowPreview'
import type { WorkflowTemplate } from '@/types/workflows'

const REFUSAL = 'Read-only template — editing is turned off'

const template = (over: Partial<WorkflowTemplate> = {}): WorkflowTemplate => ({
  id: 'tpl-1',
  name: 'Daily Briefing',
  description: 'Builds the daily briefing',
  category: 'Research',
  version: '1.0.0',
  author: 'System',
  tags: [],
  steps: [],
  inputs: [],
  outputs: [],
  metadata: {
    complexity: 'simple',
    estimatedDuration: 60,
    requiredCapabilities: [],
    dependencies: [],
    supportedAgents: [],
  },
  createdAt: '2026-01-01T00:00:00Z',
  updatedAt: '2026-01-02T00:00:00Z',
  isPublic: true,
  isCustomizable: true,
  executionCount: 3,
  successRate: 0.9,
  averageExecutionTime: 12,
  ...over,
})

function renderPreview(over: Partial<WorkflowTemplate> = {}) {
  const onEdit = vi.fn()
  const utils = render(
    <WorkflowPreview
      template={template(over)}
      onClose={vi.fn()}
      onExecute={vi.fn()}
      onEdit={onEdit}
    />
  )
  return { ...utils, onEdit }
}

describe('WorkflowPreview — the Edit refusal', () => {
  it('tips a read-only template with the reason and names the refusal', () => {
    renderPreview({ isCustomizable: false })
    const button = screen.getByRole('button', { name: 'Edit template (read-only)' })
    expect((button as HTMLButtonElement).disabled).toBe(true)
    const wrapper = button.closest('[data-tip]')
    expect(wrapper?.getAttribute('data-tip')).toBe(REFUSAL)
    expect(wrapper?.className).toContain('tooltip')
  })

  it('leaves an editable template alone — no tip, no refusal name', () => {
    renderPreview()
    const button = screen.getByRole('button', { name: 'Edit Template' })
    expect((button as HTMLButtonElement).disabled).toBe(false)
    expect(button.closest('[data-tip]')).toBeNull()
  })

  it('still hands the template to onEdit when it is editable', () => {
    const { onEdit } = renderPreview()
    fireEvent.click(screen.getByRole('button', { name: 'Edit Template' }))
    expect(onEdit).toHaveBeenCalledTimes(1)
    expect(onEdit.mock.calls[0][0].id).toBe('tpl-1')
  })
})
