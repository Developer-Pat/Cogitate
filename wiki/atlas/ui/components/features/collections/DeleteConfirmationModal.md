---
title: DeleteConfirmationModal
type: atlas-component
path: frontend/src/components/features/collections/DeleteConfirmationModal.tsx
confidence: high
updated: 2026-12-03
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# DeleteConfirmationModal

**Path**: `frontend/src/components/features/collections/DeleteConfirmationModal.tsx`
**Last Updated**: 2026-12-03

## Purpose
Confirms collection deletion: a warning glyph, the collection's name, how many items the delete takes with it (`item_count`, singular/plural), and Cancel / Delete. The house shell ([[atlas/ui/components/ui/Modal|Modal]]) at `--dialog-width-sm`; Cancel, Delete, a backdrop click and Escape all dismiss it.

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