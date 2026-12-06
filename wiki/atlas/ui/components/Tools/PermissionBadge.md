---
title: PermissionBadge
type: atlas-component
path: frontend/src/components/Tools/PermissionBadge.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# PermissionBadge

**Path**: `frontend/src/components/Tools/PermissionBadge.tsx`
**Last Updated**: 2026-12-02

## Purpose

A permission level as a DaisyUI badge: the level's label, coloured by the level, sized `sm`/`md`/`lg`,
wrapped in a `tooltip tooltip-top` whose `data-tip` is the level's **description**.

Everything it displays comes from `getPermissionLevelInfo(level)` in `@/types/toolPermissions` —
label, colour class and description. The badge itself renders no icon, despite the file's docstring
saying "with icon and label"; `showLabel={false}` therefore leaves an empty coloured badge.

The tooltip is DaisyUI's inline form, not the `ui/Tooltip` wrapper.

## Props Interface

```typescript
interface PermissionBadgeProps {
  level: PermissionLevel          // from @/types/toolPermissions
  showLabel?: boolean             // default true — false leaves the colour only
  showTooltip?: boolean           // default true — false returns the bare badge
  size?: 'sm' | 'md' | 'lg'       // default 'sm'
  className?: string
}
```

## Usage

```tsx
<PermissionBadge level="admin" size="md" />
```

Stateless.

## Related

- `frontend/src/components/Tools/ToolPermissionsManager.tsx` — primary consumer
- `frontend/src/components/Tools/CollectionPermissionRow.tsx` — row display
- `frontend/src/types/toolPermissions.ts` — `PermissionLevel`, `getPermissionLevelInfo`
