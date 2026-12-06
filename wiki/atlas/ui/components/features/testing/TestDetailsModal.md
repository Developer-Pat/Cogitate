---
title: TestDetailsModal
type: atlas-component
path: frontend/src/components/features/testing/TestDetailsModal.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# TestDetailsModal

**Path**: `frontend/src/components/features/testing/TestDetailsModal.tsx`

## Purpose

One test module in full, ordered by usefulness: the CONDITION first (when it has one),
then what it protects, its last result, its time class with the REASON (not just the
label), where it sits, and the markers it declares.

The condition is a warning alert at the top — the missing dependency decides whether the
test can run at all, so a user should not have to open anything else to learn which
service is absent.

The time class is carried with its explanation — "short" alone invites the reading "fast
on my machine", which is the claim the tier model exists to avoid. The tiers describe
DEPENDENCY, so the modal states the dependency. "Where it sits" joins the tab, the
cluster (when it has one) and the test count, singular or plural.

A module with no docstring says so in place of the description, and names where the
catalog would have read it from.

**Markup**: the house shell ([[atlas/ui/components/ui/Modal|ui/Modal]]) — a native `<dialog>` +
`showModal()`, `var(--dialog-width-lg)` (800, measured) and `p-6` — never DaisyUI's `modal-box`,
which renders 48px wide in this Tailwind v4 setup. Escape, the backdrop click and the ✕ all close it.

## Props Interface

```typescript
interface TestDetailsModalProps {
  entry: CatalogEntry
  lastResult?: { status: 'passed' | 'failed' | 'skipped'; when: string; note?: string } | null
  onClose: () => void
}
```

`lastResult` absent renders "has not run" — the absence is stated, not left blank.

## Dependencies

| Dependency | Type | Purpose |
| --- | --- | --- |
| `CatalogEntry` | Type | The row being shown in full |
| `Row` | Local component | The label/value pair, so every field is laid out identically |
| `TIME_CLASS_LABEL`, `TAB_LABEL` | Local maps | The class and tab names in user-facing words; the values are the derivation's |

## Related Components

- [[atlas/ui/components/features/testing/CatalogTable|CatalogTable]] — opens this via `onView`
- [[atlas/ui/pages/TestingDashboard|TestingDashboard]] — the parent; owns the open entry
