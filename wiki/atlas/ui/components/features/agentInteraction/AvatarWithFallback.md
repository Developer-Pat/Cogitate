---
title: AvatarWithFallback
type: atlas-component
path: frontend/src/components/features/agentInteraction/AvatarWithFallback.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# AvatarWithFallback

**Path**: `frontend/src/components/features/agentInteraction/AvatarWithFallback.tsx`
**Last Updated**: 2026-12-06

## Purpose
Avatar image with initials fallback. The fallback is **per-src**: a failed load records the failing `src` in `failedSrc`, and the initials render only while `failedSrc === src`. A remount or a genuinely new `src` therefore re-tries the image instead of trusting an old failure — one transient 404 cannot pin the initials permanently.

## Props Interface
```typescript
interface AvatarWithFallbackProps {
  src: string
  alt: string
  initials: string
  size: string   // tailwind size class, e.g. 'w-8 h-8'
}
```

## Dependencies
None (pure JSX).

## Usage Example
```tsx
<AvatarWithFallback src={agent.profileImageUrl ?? ''} alt={agent.name} initials={agent.name.slice(0,2)} size="w-8 h-8" />
```

## State Used
- `failedSrc: string | null` — the src whose load failed; `showFallback = failedSrc === src` (so a new src always starts from the image)

## Related Components
- features/agentInteraction/AgentSelector.tsx — the only consumer (agent avatars in the chat header + dropdown list).