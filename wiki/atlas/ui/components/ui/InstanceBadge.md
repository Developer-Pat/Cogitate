---
title: InstanceBadge
type: atlas-component
path: frontend/src/components/ui/InstanceBadge.tsx
confidence: high
updated: 2026-12-21
verified: 2026-12-21
tags: [type/component, domain/atlas-ui]
---
# InstanceBadge

**Path**: `frontend/src/components/ui/InstanceBadge.tsx`
**Last Updated**: 2026-12-21

## Purpose
The clone's instance number printed on an agent's avatar. The clone ruling keeps the parent's face, so two instances of a character look identical; the marker lives in the name (`Bob-2`, the lowest free n from 2 — lineage is deferred, so the name is the only signal). The badge shows that number on the avatar's bottom-right corner so two Bobs read apart at a glance without reading the name. Renders **nothing** for a base character. The number comes from `getInstanceNumber(name)` (`@/utils/agentNameUtils`): a trailing `-<n>` with n in 2–99; a base name like `Bot-2024` gets no badge.

## Props Interface
```typescript
interface InstanceBadgeProps {
  name: string                  // the agent's name — the clone marker on it is what the badge shows
  size?: 'xs' | 'sm' | 'md'     // xs for a 24px avatar (w-6), sm for 32–40px (w-8/w-10), md for 48px (w-12)
}
```

## Dependencies
- `@/utils/agentNameUtils` — `getInstanceNumber`

## Usage Example
```tsx
<span className="relative inline-flex">
  <AvatarWithFallback src={url} alt={agent.name} initials={initials} size="w-8 h-8" />
  <InstanceBadge name={agent.name} size="sm" />
</span>
```

## State Used
None — pure JSX. Absolutely positioned (`absolute -bottom-0.5 -right-0.5`), so the avatar's wrapper must be `relative`. The tooltip is DaisyUI `tooltip tooltip-top` + `data-tip="Instance N"` with the same text as `aria-label`.

## Related Components
- `frontend/src/components/features/agentInteraction/AgentSelector.tsx` — chat header + dropdown avatars
- `frontend/src/components/AgentProfiles/ProfileList.tsx` — the 48px sidebar thumbnail
- `frontend/src/components/AgentProfiles/AgentTableRow.tsx` — the 40px table thumbnail
- `frontend/src/components/sessions/SessionDetailsModal.tsx` — the 24px agent chip
