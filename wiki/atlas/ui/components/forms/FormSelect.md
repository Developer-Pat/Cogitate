---
title: FormSelect
type: atlas-component
path: frontend/src/components/forms/FormSelect.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# FormSelect

**Path**: `frontend/src/components/forms/FormSelect.tsx`

## Purpose

A labelled `<select>` bound to react-hook-form: `select select-bordered w-full`, `select-error` on
error, `select-disabled` when disabled, the required asterisk, and help text or error message below —
the same three-behaviour contract as `FormInput` (`helpText` hidden while an error shows; `required`
enforced via `register(name, { required: required && \`${label} is required\` })`; `htmlFor`/`id`
pairing on `name`).

Two details that decide what a form shows before anyone touches it:

- **The placeholder is a `disabled` option with `value=""`.** It is displayed as the initial choice
  when no option is registered yet, and once another option is picked it cannot be chosen again.
- With no `placeholder`, the browser selects the FIRST option — so a "required" select submits a
  value nobody chose unless the caller guards it.

## Props Interface

```typescript
export interface SelectOption { value: string; label: string }

export interface FormSelectProps {
  label: string
  name: string
  options: SelectOption[]
  placeholder?: string
  register: UseFormRegister<any>
  error?: FieldError
  required?: boolean
  disabled?: boolean
  className?: string
  helpText?: string
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `UseFormRegister`, `FieldError` | react-hook-form | Registration + validation errors |

## Usage

```tsx
<FormSelect label="Model" name="model" options={[{ value: 'deepseek-v4-flash', label: 'DeepSeek V4 Flash' }]} register={register} error={errors.model} placeholder="Select a model" />
```

## Related

- `frontend/src/components/forms/FormInput.tsx`, `FormCheckbox.tsx` — sibling fields
- `frontend/src/components/forms/index.ts` — the barrel that exports all three; it is the only
  importer of each, so no module in the app consumes them.
