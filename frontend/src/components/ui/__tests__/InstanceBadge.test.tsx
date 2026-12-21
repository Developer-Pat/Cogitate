/**
 * InstanceBadge — the clone's number on its avatar.
 *
 * The clone ruling keeps the parent's face, so two open Bobs look identical; the
 * number from the name marker (`Bob-2`) is what tells them apart. These tests pin the
 * marker read, the tip/aria-label, and the silence for a base character.
 */
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import InstanceBadge from '../InstanceBadge'

describe('InstanceBadge', () => {
  it('prints the instance number with its tip on an instance name', () => {
    render(<InstanceBadge name="Bob-2" />)

    const badge = screen.getByLabelText('Instance 2')
    expect(badge.textContent).toBe('2')
    expect(badge.getAttribute('data-tip')).toBe('Instance 2')
    expect(badge.className).toContain('tooltip')
    expect(badge.className).toContain('absolute')
  })

  it('renders nothing for a base character', () => {
    const { container } = render(<InstanceBadge name="Bob" />)
    expect(container.textContent).toBe('')
  })

  it('sizes the badge for the avatar it rides', () => {
    const { container } = render(<InstanceBadge name="Bob-3" size="md" />)
    expect(container.querySelector('.w-5')).not.toBeNull()
  })
})
