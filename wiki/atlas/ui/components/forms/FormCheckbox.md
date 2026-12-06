---
title: FormCheckbox
type: atlas-component
path: frontend/src/components/forms/FormCheckbox.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# FormCheckbox

**Path**: `frontend/src/components/forms/FormCheckbox.tsx`

## Purpose

A react-hook-form checkbox with its label beside it: `checkbox checkbox-primary` (`checkbox-error`
when the field errors, `checkbox-disabled` when disabled), the label text with a required asterisk,
then help text or the error message, indented `ml-9` to line up under the label.

The label element WRAPS the input, so the association is structural — the component passes no `id`
and no `htmlFor`. That also means clicking the label toggles the box.

Same two rules as the other fields: `helpText` is hidden while an error shows, and `required` is
enforced through `register(name, { required: required && \`${label} is required\` })`.

## Props Interface

```typescript
export interface FormCheckboxProps {
  label: string
  name: string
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
<FormCheckbox label="Enable notifications" name="notify" register={register} error={errors.notify} />
```

## Related

- `frontend/src/components/forms/FormInput.tsx`, `FormSelect.tsx` — sibling fields
- `frontend/src/components/forms/index.ts` — the barrel that exports all three; it is the only
  importer of each, so no module in the app consumes them.
