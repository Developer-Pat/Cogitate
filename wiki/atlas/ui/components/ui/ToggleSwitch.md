---
title: ToggleSwitch
type: atlas-component
path: frontend/src/components/ui/ToggleSwitch.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# ToggleSwitch

**Path**: `frontend/src/components/ui/ToggleSwitch.tsx`

## Purpose

A hand-built sliding switch — not DaisyUI's `toggle`: a `sr-only` checkbox, a rounded track and an
absolutely-positioned knob that translates on `checked`, wrapped with an optional label and
description in a `<label>` (so clicking the text toggles it).

Colours: the track is `bg-success` when on and `bg-base-300` when off — green means "on" here, not
the theme's primary. The disabled state dims the whole label (`opacity-50 cursor-not-allowed`) and
the label text switches to `text-disabled`.

Two consequences of the markup:

- The checkbox is `sr-only`, and nothing in the component styles `:focus-visible` on the track, so a
  keyboard user gets no visible focus indication.
- `onChange` is additionally guarded by `!disabled` inside the handler, on top of the `disabled`
  attribute — belt and braces, same result.

## Props Interface

```typescript
interface ToggleSwitchProps {
  checked: boolean
  onChange: (checked: boolean) => void
  label?: string
  description?: string
  disabled?: boolean            // default false
  size?: 'sm' | 'md' | 'lg'     // default 'md'
}
```

Sizes: `sm` `w-10 h-5` / `md` `w-14 h-8` / `lg` `w-16 h-9`, each with its own knob and travel.

## Usage

```tsx
<ToggleSwitch
  checked={compactMode}
  onChange={setCompactMode}
  label="Compact mode"
  description="Tighter spacing in lists and tables"
/>
```

Controlled — no internal state.

## Consumers

Three modules import it: `components/ui/settings/ThemeSelector.tsx` (the four enhancement toggles —
Enable Animations, Reduced Motion, High Contrast, Auto Theme), `components/settings/LoggingConfigPanel.tsx`
(the logging switches) and `components/AgentProfiles/ProfileDetail.tsx`.
