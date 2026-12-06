---
title: CollectionPermissionRow
type: atlas-component
path: frontend/src/components/Tools/CollectionPermissionRow.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# CollectionPermissionRow

**Path**: `frontend/src/components/Tools/CollectionPermissionRow.tsx`
**Last Updated**: 2026-12-02

## Purpose

One `<tr>` of the collection-permissions table: the collection's name with "Updated <date>" beneath,
its permission level, its member count and a Remove button.

The level is not a `<select>` — it is a DaisyUI **dropup**: a `badge` (coloured and labelled from
`PERMISSION_LEVELS[level]`) with a chevron, `tabIndex={0}`, opening
`dropdown-content dropdown-top` listing every level with its description. Choosing one calls
`onPermissionChange(collection_id, level)`; the current level is marked `active`.

Notes on the markup: the menu entries are `<a>` elements with `onClick` and no `href` — reachable by
Tab, but not focusable-then-activatable by Enter/Space the way a button is. The member count reads
`N items` or an em dash at zero. Remove (`btn btn-xs btn-error btn-outline`) is disabled while
`isLoading`.

## Props Interface

```typescript
interface CollectionPermissionRowProps {
  permission: ToolPermissionSummary       // collection_id, collection_name, permission_level, member_count, updated_at
  onPermissionChange: (collectionId: string, newLevel: PermissionLevel) => void
  onRemove: (collectionId: string) => void
  isLoading?: boolean                     // default false — disables Remove only
}
```

Controlled and stateless; the dropdown's own open/close is DaisyUI's.

## Usage

```tsx
<CollectionPermissionRow permission={p} onPermissionChange={setLevel} onRemove={remove} />
```

## Related

- `frontend/src/components/Tools/ToolPermissionsManager.tsx` — the table that renders these rows
- `frontend/src/components/Tools/PermissionBadge.tsx` — the read-only level badge (this row is its interactive cousin)
- `frontend/src/types/toolPermissions.ts` — `PERMISSION_LEVELS`, `ToolPermissionSummary`
