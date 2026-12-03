/**
 * `ToolConfigModal` — the P0 half of the shell conversion (atlas components walk, entry 41).
 *
 * What these pin: the modal renders through the native `<dialog>` shell (so Escape reaches the
 * parent), a tool with NO schema still opens with its stored config in the JSON tab instead of
 * an empty textarea, and Save hands the parsed config back.
 */
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ToolConfigModal } from '../ToolConfigModal'
import type { AgentToolResponse } from '@/types/tools'

const tool = (overrides: Partial<AgentToolResponse> = {}): AgentToolResponse => ({
  id: 'at-1',
  agent_id: 'agent-1',
  tool_id: 'tool-1',
  is_enabled: true,
  priority: 1,
  config: {},
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  tool: {
    id: 'tool-1',
    name: 'web_search',
    slug: 'web-search',
    description: 'Search the web',
    icon: null,
    color: null,
    category: null,
    config_schema: {},
  },
  ...overrides,
})

describe('ToolConfigModal', () => {
  it('renders inside the native dialog shell', () => {
    const { container } = render(<ToolConfigModal onClose={vi.fn()} onSave={vi.fn()} agentTool={tool()} />)
    const dialog = container.querySelector('dialog')
    expect(dialog).not.toBeNull()
    expect(dialog!.open).toBe(true)
    expect(dialog!.getAttribute('aria-label')).toBe('Configure web_search')
  })

  it('THE ESCAPE PATH: a close event on the dialog reaches the parent', () => {
    const onClose = vi.fn()
    const { container } = render(<ToolConfigModal onClose={onClose} onSave={vi.fn()} agentTool={tool()} />)
    container.querySelector('dialog')!.dispatchEvent(new Event('close'))
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('a schema-less tool seeds the JSON tab from the stored config, not an empty string', () => {
    render(
      <ToolConfigModal
        onClose={vi.fn()}
        onSave={vi.fn()}
        agentTool={tool({ config: { mode: 'fast' } })}
      />
    )
    // The Form tab's verdict is unchanged...
    expect(screen.getByText('This tool has no configuration options.')).toBeTruthy()
    // ...and the JSON tab carries the stored config instead of an empty textarea.
    fireEvent.click(screen.getByRole('tab', { name: 'JSON Editor' }))
    const editor = screen.getByRole('textbox') as HTMLTextAreaElement
    expect(JSON.parse(editor.value)).toEqual({ mode: 'fast' })
  })

  it('renders a schema field and saves the edited config', () => {
    const onSave = vi.fn()
    const withSchema = tool({
      tool: {
        ...tool().tool!,
        config_schema: {
          type: 'object',
          properties: { region: { type: 'string', title: 'Region', default: 'eu' } },
          required: [],
        },
      },
    })
    render(<ToolConfigModal onClose={vi.fn()} onSave={onSave} agentTool={withSchema} />)
    const input = screen.getByDisplayValue('eu') as HTMLInputElement
    fireEvent.change(input, { target: { value: 'us' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save Configuration' }))
    expect(onSave).toHaveBeenCalledWith('tool-1', { region: 'us' })
  })

  it('blocks Save while the JSON is invalid', () => {
    render(<ToolConfigModal onClose={vi.fn()} onSave={vi.fn()} agentTool={tool()} />)
    fireEvent.click(screen.getByRole('tab', { name: 'JSON Editor' }))
    fireEvent.change(screen.getByRole('textbox'), { target: { value: '{ nope' } })
    expect(screen.getByText('Invalid JSON')).toBeTruthy()
    const save = screen.getByRole('button', { name: 'Save Configuration' }) as HTMLButtonElement
    expect(save.disabled).toBe(true)
  })
})
