/**
 * The house modal shell.
 *
 * The point of the shell is the behaviour a hand-rolled overlay never had: the native dialog's
 * own Escape (which arrives as a `close` event) must reach the parent, the backdrop must close,
 * a click inside the panel must not, and the panel must carry the width TOKEN — never a
 * `max-w-*` class, which resolves against the spacing namespace in this Tailwind v4 setup.
 */
import { describe, it, expect, vi } from 'vitest'
import { render, fireEvent } from '@testing-library/react'
import Modal from '../Modal'

const openDialog = (container: HTMLElement) => container.querySelector('dialog') as HTMLDialogElement
const panelOf = (container: HTMLElement) => openDialog(container).firstElementChild as HTMLDivElement

describe('the house modal shell', () => {
  it('mounts a native dialog that is OPEN on mount', () => {
    const { container } = render(
      <Modal onClose={vi.fn()} label="Test modal">
        <p>Body</p>
      </Modal>
    )
    const dialog = openDialog(container)
    expect(dialog).not.toBeNull()
    expect(dialog.open).toBe(true)
    expect(dialog.getAttribute('aria-label')).toBe('Test modal')
  })

  it('THE ESCAPE PATH: the dialog’s own close event reaches the parent', () => {
    const onClose = vi.fn()
    const { container } = render(
      <Modal onClose={onClose} label="Test modal">
        <p>Body</p>
      </Modal>
    )
    // Escape on a native dialog closes it itself and fires `close`; jsdom has no native Escape,
    // so the event is what stands in for the key press.
    openDialog(container).dispatchEvent(new Event('close'))
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('closes on a backdrop click but not on a click inside the panel', () => {
    const onClose = vi.fn()
    const { container } = render(
      <Modal onClose={onClose} label="Test modal">
        <p>Body</p>
      </Modal>
    )
    fireEvent.click(panelOf(container))
    expect(onClose).not.toHaveBeenCalled()
    fireEvent.click(openDialog(container))
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('sizes the panel with the dialog width TOKEN, not a max-w class', () => {
    const { container } = render(
      <Modal onClose={vi.fn()} label="Test modal" width="var(--dialog-width-lg)">
        <p>Body</p>
      </Modal>
    )
    const panel = panelOf(container)
    expect(panel.style.width).toBe('min(var(--dialog-width-lg), 95vw)')
    expect(panel.className).not.toMatch(/\bmax-w-/)
    expect(panel.className).not.toMatch(/\bmodal-box\b/)
    // The token without padding clips the content — both are part of the pattern.
    expect(panel.className).toMatch(/\bp-6\b/)
  })

  it('gives the panel the caret (tabIndex -1)', () => {
    const { container } = render(
      <Modal onClose={vi.fn()} label="Test modal">
        <p>Body</p>
      </Modal>
    )
    expect(panelOf(container).getAttribute('tabindex')).toBe('-1')
  })

  it('THE NESTED ESCAPE RULE: one cancel closes the TOP dialog only', () => {
    const outerClose = vi.fn()
    const innerClose = vi.fn()
    const { container } = render(
      <Modal onClose={outerClose} label="Outer">
        <p>Outer body</p>
        <Modal onClose={innerClose} label="Inner">
          <p>Inner body</p>
        </Modal>
      </Modal>
    )
    const [outer, inner] = [...container.querySelectorAll('dialog')] as HTMLDialogElement[]
    // Chrome fires `cancel`/closes EVERY open modal for one Escape press; the shell routes the key
    // itself, so the innermost dialog closes and the one under it stays put.
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
    expect(inner.open).toBe(false)
    expect(innerClose).toHaveBeenCalledTimes(1)
    expect(outer.open).toBe(true)
    expect(outerClose).not.toHaveBeenCalled()

    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
    expect(outer.open).toBe(false)
    expect(outerClose).toHaveBeenCalledTimes(1)
  })
})
