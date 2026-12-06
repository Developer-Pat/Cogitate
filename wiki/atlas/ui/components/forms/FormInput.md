---
title: FormInput
type: atlas-component
path: frontend/src/components/forms/FormInput.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# FormInput

**Path**: `frontend/src/components/forms/FormInput.tsx`

## Purpose

A labelled `<input>` bound to react-hook-form: full-width `input input-bordered`, a required
asterisk, `input-error` when the field errors, `input-disabled` when disabled, and design-token
styling (`--form-input-bg/border/text/radius/padding`, `--form-label-color`,
`--form-help-text-alt-color`, `--form-error-color`) rather than fixed colours.

Behaviour worth knowing:

- Required is enforced through `register(name, { required: required && \`${label} is required\` })`, so
  clearing the field produces a message naming the label.
- **`helpText` is hidden while an error is showing** — the two never appear together.
- The label is `htmlFor={name}` and the input carries `id={name}`, so the association works; two
  FormInputs sharing a `name` on one page would collide.

## Props Interface

```typescript
export interface FormInputProps {
  label: string
  name: string
  type?: 'text' | 'email' | 'password' | 'number' | 'url'  // default 'text'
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
<FormInput label="Provider API key" name="apiKey" type="password" register={register} error={errors.apiKey} required />
```

## Related

- `frontend/src/components/forms/FormCheckbox.tsx`, `FormSelect.tsx` — sibling fields
- `frontend/src/components/forms/index.ts` — the barrel that exports all three; it is the only
  importer of each, so no module in the app consumes them.
