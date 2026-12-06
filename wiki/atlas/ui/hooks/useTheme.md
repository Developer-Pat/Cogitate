---
title: useTheme
type: atlas-hook
path: frontend/src/hooks/useTheme.ts
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---
# useTheme

**Path**: `frontend/src/hooks/useTheme.ts`
**Type**: hook (multi-export)

## Purpose
Theme management — the stored preference, the resolved light/dark, set/toggle, and a luminance test other surfaces use to pick a palette.

## Exported API
```typescript
export const useTheme = () => ({
  theme: storedTheme,      // ThemeMode, from localStorage 'cogitate-theme' (default 'auto')
  resolvedTheme,           // 'light' | 'dark'
  setTheme, toggleTheme, isDark, isLight,
})
export const isDarkThemeByLuminance = (): boolean
```
`ThemeMode` = `light | dark | night | synthwave | dracula | business | luxury | forest | black | auto`.

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| useLocalStorage | hooks/useLocalStorage.ts | The preference persists under `cogitate-theme` |
| `--color-base-100` | computed CSS | What "dark" is measured on |

## Usage Example
```tsx
const { theme, setTheme, toggleTheme, isDark } = useTheme()
```

## State / Data Flow
- **Resolution is by darkness, not by name**: `auto` follows `prefers-color-scheme`; `light` is light; every other theme is judged by the lightness of the computed `--color-base-100` (OKLCH, L < 0.5 = dark). That is why there is no hardcoded theme table to keep in step with DaisyUI.
- Applying a theme sets BOTH the `light`/`dark` class on `<html>` and the `data-theme` attribute; `auto` is written as the RESOLVED value, because DaisyUI does not know the name `auto`.
- In `auto`, a live `prefers-color-scheme` change re-applies the theme without a reload.
- `toggleTheme` flips against the resolved theme and stores `light`/`dark` — the stored preference stops saying `auto` after the first toggle.
- `isDarkThemeByLuminance()` is exported for surfaces that must pick their own palette — the wiki viewer's Mermaid diagrams decide dark-vs-light this way rather than by theme name.

## Related
- `components/ui/settings/ThemeSelector.tsx` — the picker
- `frontend/src/index.css` — the DaisyUI theme definitions the luminance test reads