---
title: usePageTitle
type: atlas-hook
path: frontend/src/hooks/usePageTitle.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---
# usePageTitle

**Path**: `frontend/src/hooks/usePageTitle.tsx`
**Type**: hook (multi-export)

## Purpose
Page title management — the document title, plus a `react-helmet-async` head for the meta description.

## Exported API
```typescript
export function usePageTitle(title: string, description?: string)
export function useDynamicPageTitle(baseTitle: string, parentTitle?: string, description?: string)
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| react-helmet-async | Library | `<Helmet>` title + meta description |
| formatPageTitle, getDynamicPageTitle | config/pageTitles | Title formatting |

## Usage Example
```tsx
usePageTitle('Dashboard', 'System overview and quick actions')
useDynamicPageTitle(session.name, 'Sessions')
```

## State / Data Flow
- Sets `document.title` **immediately** in an effect (the Helmet render is for the head and for SSR), and restores the previous title on unmount
- `useDynamicPageTitle` composes `baseTitle` + `parentTitle` through `getDynamicPageTitle`
- An optional `description` becomes a `<meta name="description">`

## Related
- Every page — the title hooks are the reason a tab reads `<page> · Cogitate`
- `config/pageTitles.ts` — the title format