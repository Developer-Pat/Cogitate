---
title: DeleteConfirmationModal
type: atlas-component
path: frontend/src/components/features/collections/DeleteConfirmationModal.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# DeleteConfirmationModal

**Path**: `frontend/src/components/features/collections/DeleteConfirmationModal.tsx`
**Last Updated**: 2026-12-02

## Purpose
Confirms collection deletion: a warning glyph, the collection's name, how many items the delete takes with it (`item_count`, singular/plural), and Cancel / Delete. A fixed-overlay `<div>` (`fixed inset-0 z-[9999]`, `--dialog-width-sm`), not `<dialog className="modal">`; Cancel and the Delete button are the only ways out (no backdrop click, no Escape).

## Props Interface
```typescript
interface DeleteConfirmationModalProps {
  collection: Collection
  onClose: () => void
  onConfirm: (id: string) => void
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| Collection | types/collections | Data shape |

## Usage Example
```tsx
<DeleteConfirmationModal collection={c} onClose={() => setDel(null)} onConfirm={(id) => del(id)} />
```

## State Used
None — controlled.

## Related Components
- features/collections/CollectionCard.tsx — delete action opens this
- pages/CollectionsManagement.tsx — owner