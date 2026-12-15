---
title: Modal Dialogs
type: atlas-devnote
category: frontend
order: 4
confidence: high
updated: 2026-12-15
tags: [type/dev-notes, domain/frontend]
---

# Modal Dialogs — THE PROCEDURE

> **THE HOUSE SHELL IS THE PATTERN.** `components/ui/Modal` — a native
> `<dialog className="modal">` opened with `showModal()` — is what a modal in this
> app renders through. It carries Escape, focus containment, focus return, the top
> top layer and the one-Escape-one-modal router — which a hand-rolled overlay has to
> re-earn every time, and usually does not. REACH FOR IT FIRST.

## The pattern (copy this, do not hand-roll)

```tsx
<Modal
  onClose={onClose}
  label="Delete this run"                    // the dialog's aria-label
  width="var(--dialog-width-md)"             // sm 500 · md 600 · lg 800 · xl 1000
  dismissible={!pending}                     // Escape/backdrop off while a write is in flight
>
  {/* the content — the title, the body, the actions */}
</Modal>
```

Mounted is open: render it only while the surface should be up, never pass an `isOpen` prop.
The shell owns the panel (`p-6`, the width token, `max-h-[90vh]` and the scroll) — pass
`padded={false}` only for a surface whose sections carry their own inset, and `panelClassName`
for the rest.

**When a plain overlay is still right:** a surface that is not a dialog at all — a right-side
drawer ([[atlas/ui/components/help/HelpModal|HelpModal]]), a report viewer built as a fixed
header + scrolling body, or a transparent click-capture layer behind a dropdown or flyout. Those
have no centred panel to shell; the rule for them is unchanged (never `modal-box`, never a named
`max-w-*`, and measure the panel).

## The hand-rolled overlay (what the shell replaces — reference only)

```tsx
<div
  className="fixed inset-0 z-[9999] flex items-center justify-center p-4 bg-black/50"
  onClick={() => onClose()}
>
  <div
    className="bg-base-100 rounded-lg shadow-xl max-h-[90vh] overflow-y-auto p-6"
    style={{ width: 'min(var(--dialog-width-md), 95vw)' }}
    onClick={(e) => e.stopPropagation()}
  >
    {/* the content — the title, the body, the actions */}
  </div>
</div>
```

## The rules

1. **NEVER use the DaisyUI `modal-box` class.** In this Tailwind v4
   setup it renders at **48px wide** — and the `max-w-*` classes that
   look like a fix are broken too (see the section below: `max-w-md` is 16px,
   `max-w-lg` is 24px, `max-w-xl` is `none`). The only safe forms are a
   `.modal.modal-open` wrapper or a native `<dialog>.showModal()` — and
   even those are NOT the house style.
2. **The width var AND `p-6` — BOTH required.** The var without
   padding clips the content at the edges ("the display clipped").
   The vars live in `styles/tokens.css`: `--dialog-width-sm` 500 /
   `md` 600 / `lg` 800 / `xl` 1000 / `full` 95vw. Pick by content:
   md for the confirmations + the simple forms, lg/xl for the
   data-heavy.
3. **The overlay clicks close** (`onClick` on the fixed overlay);
   the panel stops the propagation (`onClick={(e) => e.stopPropagation()}`).
4. **The props contract**: `onClose: () => void` always + the action
   callbacks (`onCreate`, `onSave`, ...). The open state is the
   parent's (the conditional render).

## VERIFY (the step everyone skips — the reason it recurs)

After building: open the modal and measure.

```js
document.querySelector('.modal-open, [class*="rounded-lg"]')?.getBoundingClientRect().width
```

md = 600, lg = 800. If it says **48 — you used modal-box** (or the
width var's missing). Fix it before the user sees it.

---

## THE SAME TRAP, WIDER: `max-w-*` is NOT what it says (measured, live page)

**Any `max-w-sm|md|lg` in this setup resolves against the project's SPACING
namespace, not Tailwind's container scale** — the `--container-*` tokens are not
defined anywhere (`tokens.css` defines `--spacing-md: 1rem`, `--spacing-lg:
1.5rem`, and the numbers come out exactly those). Measured by probing classes on
the running app:

| class | resolves to | meant |
|---|---|---|
| `max-w-md` | **16px** | 28rem |
| `max-w-lg` | **24px** | 32rem |
| `max-w-xl` | **none** | 36rem |

**What it looks like:** a block child of an `items-center` column flex is sized by
its max-width, so the text comes out **one word per line** in a 16px column —
a hair different from the modal symptom, and the same cause. The user-testing
page's Live-tab empty state reads exactly like that when sized with `max-w-md`:
*"Start / one / from / Runnable, / Conditional…"*.

**`w-full` does NOT rescue it.** `width: 100%` is still capped by the broken
max-width; the box stays 16px.

**THE RULE: never size a content box with `max-w-*`.** Use the house token for a
one-column explanation — `style={{ maxWidth: 'var(--content-measure)' }}` (see
`design-tokens.md`) — or `min(var(--dialog-width-md), 95vw)` as this template does.

**THE SILENT VARIANT**: a panel sized with `max-w-5xl` resolves to
**`none`** in this setup — so the panel is as wide as its `w-full` parent happens to make it
(**measured: the overlay 1280px, the panel ~1248px inside the `p-4`**) and
`computedStyle.maxWidth` reads `none`. Nothing looks broken, which is the point: the tiny values
below ANNOUNCE themselves, and `none` does not. Such a panel is wide by luck, and a change to its
parent silently takes that away. The Model Browser panel in `ProviderDashboard.tsx` carries
`min(var(--dialog-width-xl), 95vw)` — the token for a data-heavy panel — and the same VERIFY step
proves it: **1000px, the token, no viewport overflow.** Prefer the token:

```
style={{ width: 'min(var(--dialog-width-lg), 95vw)' }}
```

**A census of `max-w-sm|md|lg` in `frontend/src` returns ZERO.** Every named-key site uses an
explicit width — `max-w-[24rem]`, `w-56`, `--content-measure` via `style`, or
`max-w-[var(--dialog-width-sm)]` — because a named key resolves against this project's spacing
namespace (`max-w-md` = 16px) instead of the container scale. The alternative root fix, defining
`--container-sm|md|lg|xl|2xl` in the `@theme` block of `tokens.css`, would repair every such
class at once but would also re-bless the class the house rule forbids; it stays a deliberate
option, not a drive-by. A new `max-w-*` named key in a diff is therefore a DEFECT, not a style
choice — grep the diff for `max-w-(xs|sm|md|lg|xl|2xl)` and measure the block.

---

## Nested modals — one Escape must close ONE of them

Two native `<dialog className="modal">` shells can be open at once — the Manage Tools modal with a
tool's config modal inside it. The browser does NOT give a one-level Escape there: one press fires
`cancel` on BOTH dialogs (measured, with a listener on each), and that `cancel` cannot be cancelled —
`preventDefault()` leaves `defaultPrevented === false`. Both close.

What works:

- take Escape at the KEYDOWN, capture phase, on `document` — `preventDefault()` there DOES stop the
  browser closing the dialog (measured: it stays open);
- let only the INNERMOST open shell act — the last `dialog.modal[open]` in DOCUMENT order, which is
  the nested one, because a nested dialog is a descendant;
- and have every other shell bail on `e.defaultPrevented`: the innermost's handler runs first, and
  the dialog it closes changes the `[open]` list for the handlers behind it.

Also measured: reparenting an open dialog (a portal to `body`) after
`showModal()` takes it out of the top layer's close routing — Escape then closes the OTHER dialog.
Do not reparent an open dialog.

---

## A `data-tip` bubble can make the panel scroll sideways

The panel is `overflow-y: auto`, and CSS computes `overflow-x` to `auto` when the other axis is not
`visible`. DaisyUI's tooltip bubble is an absolutely positioned `::before`/`::after` that is wider than
its button, so a `data-tip` on a RIGHT-ALIGNED action puts text past the panel's content box and the
panel grows a horizontal scrollbar (an 800px panel measured 785 client / 813 scroll; `.modal-action`
737 / 789). The app's own content column is `overflow-y: auto` too, so the same tax appears as a page
scrollbar on any surface with an edge-aligned tip — the Dashboard and the Message Center both had one.

`overflow-x: hidden` on the panel hides the bar and clips every bubble that points outward, so it is
not the fix. Tips near an edge go through `components/ui/PortalTooltip.tsx`.

**Inside a modal, the portal host is the DIALOG, not `document.body`.** A dialog opened with
`showModal()` lives in the top layer, above every z-indexed element in the body: a body portal renders
the bubble BEHIND the panel and it is invisible. `PortalTooltip` resolves its host with
`anchor.closest('dialog[open]') ?? document.body`, which keeps the bubble out of the panel's overflow
AND inside the top layer. Its bubble is sized from its own text (capped by `maxWidth`), so a short tip
does not read as a paragraph-wide bar.

Verify a panel with `scrollWidth === clientWidth` while the tip is hovered, not only after load.

## Converting an existing site

`grep 'className="[^"]*modal-box'` is the census — a hand enumeration misses sites.

- **`modal modal-open` div** → `<Modal>`: the div had no Escape, no focus containment and no focus
  return; do not port the backdrop `onClick`/`stopPropagation`, the shell owns both.
- **`ref` + `showModal()`/`close()`** → conditional render on the state that already drives the ref
  (`{showDeleteConfirm && <Modal …>}`), and delete the `showModal` effect.
- **`<dialog open={flag}>`** (never modal — no Escape, no top layer) → conditional render.
- **Width**: `max-w-3xl`/`max-w-4xl` pairs with the index.css rescue, but the token is the point —
  `lg` for a detail pane, `md` for a form/confirmation, `sm` for a short confirm.
- **Tests**: a test asserting `dialog.querySelector('.modal')?.open === false` for the closed state
  encodes the always-mounted dialog. Mounted-is-open means **no dialog in the DOM** — assert absence,
  and if the "nothing to show" case was only visible through the closed dialog's text, assert the
  surface that DOES speak (a message-centre toast, a switch label) instead.

## Why the procedure leads

The trap takes two shapes: `modal-box` renders **48px wide** (one character per line), or — paired
with a fixed overlay — a dark mask with no visible box at all; the width classes do nothing either
way. VERIFY (`getBoundingClientRect`) reads 48 (or 8) instead of the token, and catches it before
the user sees it. `SchedulerModal` is the working example to copy verbatim. **Knowing about the
trap is not the same as following the procedure: copy the template, then measure.**
