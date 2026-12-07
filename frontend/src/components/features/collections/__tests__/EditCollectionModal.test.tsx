/**
 * comp 23 / D5 — the collection type is fixed once the collection exists.
 *
 * The picker offered five types; the buttons set local state that `handleSubmit` never sent, and the
 * backend's `CollectionUpdate` has no `entity_type`, so a click changed nothing and Save ignored it.
 * The type governs which items the collection accepts, so the honest surface states it read-only.
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@/test/test-utils'
import { EditCollectionModal } from '../EditCollectionModal'

const COLLECTION = {
  id: '7023a57c',
  name: 'Search Kit',
  description: 'search tools',
  color: 'primary',
  icon: '🔍',
  entity_type: 'tool',
} as never

describe('EditCollectionModal — the type is not a control', () => {
  it('shows the type read-only, with the reason, and no picker buttons', () => {
    render(<EditCollectionModal collection={COLLECTION} onClose={vi.fn()} onSave={vi.fn()} />)

    // The current type is stated...
    expect(screen.getByText('Tools')).toBeTruthy()
    // ...the alternatives are not offered as controls...
    const labels = screen.getAllByRole('button').map(b => b.textContent || '')
    expect(labels.some(t => /Agents|Providers|Macro Sets|Templates/.test(t))).toBe(false)
    // ...and the surface says why.
    expect(screen.getByText(/fixed once the collection exists/i)).toBeTruthy()
  })

  it('saves without a type field', () => {
    const onSave = vi.fn()
    render(<EditCollectionModal collection={COLLECTION} onClose={vi.fn()} onSave={onSave} />)

    // Save is disabled until something changes; rename, then save.
    fireEvent.change(screen.getByPlaceholderText(/e\.g\., Math Teaching Tools/i), {
      target: { value: 'Search Kit v2' },
    })
    fireEvent.click(screen.getByRole('button', { name: /save changes/i }))

    const payload = onSave.mock.calls[0][1]
    expect(payload).not.toHaveProperty('entity_type')
    expect(payload.name).toBe('Search Kit v2')
  })
})
