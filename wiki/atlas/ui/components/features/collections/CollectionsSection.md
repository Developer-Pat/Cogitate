---
title: CollectionsSection
type: atlas-component
path: frontend/src/components/features/collections/CollectionsSection.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# CollectionsSection

**Path**: `frontend/src/components/features/collections/CollectionsSection.tsx`
**Last Updated**: 2026-12-02

## Purpose
Section wrapper with a title and count pill, laying children out in a responsive grid (`grid`, 1→4 columns by breakpoint) or a stacked list (`flex flex-col`).

## Props Interface
```typescript
interface CollectionsSectionProps {
  title: string
  count: number
  viewMode: 'grid' | 'list'
  children: ReactNode
}
```

## Dependencies
None (pure JSX).

## Usage Example
```tsx
<CollectionsSection title="Agents" count={3} viewMode={vm}>{cards}</CollectionsSection>
```

## State Used
None.

## Related Components
- features/collections/CollectionCard.tsx — typical child
- pages/CollectionsManagement.tsx — page using sections