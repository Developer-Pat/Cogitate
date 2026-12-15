/**
 * The per-agent tool record readout: the profile detail's card and the profile
 * list's compact line. Nothing recorded → nothing rendered (never a zero row).
 */
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ToolRecordReadout } from '../ToolRecordReadout'
import type { ToolRecord } from '@/utils/toolRecord'

const record: ToolRecord = {
  turns: 26,
  turns_offers_recorded: 0,
  turns_offered: 0,
  calls: 99,
  blocked: 0,
  attempts: 99,
  failures: 1,
  failures_by_type: { HTTPError: 1 },
  failures_unnamed: 0,
  last_at: '2026-12-08T02:44:37',
}

describe('ToolRecordReadout', () => {
  it('renders nothing without a record or with zero recorded turns', () => {
    const { container: a } = render(<ToolRecordReadout record={null} />)
    expect(a.textContent).toBe('')
    const { container: b } = render(<ToolRecordReadout record={{ ...record, turns: 0 }} compact />)
    expect(b.textContent).toBe('')
  })

  it('renders the full card with the numbers and their aria sentence', () => {
    render(<ToolRecordReadout record={record} />)

    expect(screen.getByText('Tool record')).toBeTruthy()
    expect(screen.getByText('26 chat turns')).toBeTruthy()
    expect(screen.getByText('tools offered: not recorded')).toBeTruthy()
    expect(screen.getByText('99 calls · 0 refused')).toBeTruthy()
    expect(screen.getByText('1 failure: HTTPError 1')).toBeTruthy()
    const node = screen.getByLabelText(/Tool record: 26 recorded chat turns/)
    expect(node.getAttribute('aria-label')).toContain('tools offered: not recorded')
  })

  it('renders the compact line without the card heading', () => {
    render(<ToolRecordReadout record={record} compact />)

    expect(screen.queryByText('Tool record')).toBeNull()
    expect(screen.getByText('99 calls · 0 refused · 1 failure: HTTPError 1')).toBeTruthy()
  })
})
