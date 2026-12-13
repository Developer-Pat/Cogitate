// For more info, see https://github.com/storybookjs/eslint-plugin-storybook#configuration-flat-config-format
import storybook from "eslint-plugin-storybook";

import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'
import { globalIgnores } from 'eslint/config'

// Import custom store usage plugin
import storeUsagePlugin from './eslint-plugin-store-usage.js'

export default tseslint.config([
  // BUILD OUTPUT IS NOT SOURCE (2026-11-25). `storybook-static` is gitignored but was
  // still being linted, so a local Storybook build turned `npm run lint` into 13
  // "Definition for rule … was not found" errors in a minified bundle — noise that
  // reads as a broken config and hides the one real finding underneath it.
  globalIgnores(['dist', 'storybook-static']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      js.configs.recommended,
      tseslint.configs.recommended,
      reactHooks.configs.flat['recommended-latest'],
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      ecmaVersion: 2020,
      globals: globals.browser,
    },
    plugins: {
      'store-usage': storeUsagePlugin,
    },
    rules: {
      // Custom store usage rules
      'store-usage/no-deprecated-stores': 'error',
      'store-usage/no-dual-agent-store': 'error',
      'store-usage/prefer-cognitive-hub-for-agent-state': 'warn',
      
      // Standard rules
      'no-unused-vars': 'off',
      '@typescript-eslint/no-unused-vars': ['error', { 
        argsIgnorePattern: '^_',
        varsIgnorePattern: '^_'
      }],

      // THE COMPILER RULES ARE NOT THIS APP'S. v7 defaults every React Compiler
      // rule on; nothing here compiles with the compiler (no
      // babel-plugin-react-compiler in the build), so the rules report against a
      // transform that never runs. Measured when the plugin moved 5→7: 152 errors
      // in 95 of 616 files — set-state-in-effect 96, immutability 26, refs 17,
      // purity 7, static-components 3, preserve-manual-memoization 3,
      // incompatible-library 2. Turning them off is the config that matches the
      // build; adopting the compiler is the work that would earn them back.
      'react-hooks/set-state-in-effect': 'off',
      'react-hooks/immutability': 'off',
      'react-hooks/refs': 'off',
      'react-hooks/purity': 'off',
      'react-hooks/static-components': 'off',
      'react-hooks/preserve-manual-memoization': 'off',
      'react-hooks/incompatible-library': 'off',
    },
  },
], storybook.configs["flat/recommended"]);
