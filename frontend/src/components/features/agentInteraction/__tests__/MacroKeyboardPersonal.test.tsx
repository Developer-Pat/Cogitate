/**
 * THE PERSONAL META TOPIC IN THE KEYBOARD (Track D, 2026-12-22).
 *
 * The API composes an agent's personal sets into one "Personal" meta topic
 * (id -1) whose mappings carry a NAMESPACED topic (`personal:<key>:<topic>`)
 * plus a display `label`. Pin:
 * 1. the F keys resolve the namespaced set's prompts (lookup by topic key);
 * 2. the M keys show the LABEL, not the namespaced topic;
 * 3. a store-controlled mapping index lands the keyboard on the chosen set.
 */
import { render } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import MacroKeyboard from '../MacroKeyboard';

const noop = () => {};

const MACRO_SETS = [
  {
    id: -1,
    mode_slug: 'agent',
    topic: 'personal:bob:Tech Watch',
    name: 'Tech Watch',
    description: '',
    is_active: true,
    f1_macro: 'Check the chips',
    f2_macro: '',
    f3_macro: '',
    f4_macro: '',
    f5_macro: '',
  },
  {
    id: -2,
    mode_slug: 'agent',
    topic: 'personal:bob:World Desk',
    name: 'World Desk',
    description: '',
    is_active: true,
    f1_macro: 'World headlines above',
    f2_macro: '',
    f3_macro: '',
    f4_macro: '',
    f5_macro: '',
  },
];

const PERSONAL_TOPIC = {
  id: -1,
  name: 'Personal',
  slug: 'personal',
  description: "bob's own macro sets",
  namespace: 'agent',
  topic_mappings: [
    { topic: 'personal:bob:Tech Watch', slot_start: 'F1', label: 'Tech Watch' },
    { topic: 'personal:bob:World Desk', slot_start: 'F6', label: 'World Desk' },
  ],
};

const renderKeyboard = (props: Record<string, unknown> = {}) =>
  render(
    <MacroKeyboard
      onMacroSelect={noop}
      compact={true}
      metaTopics={[PERSONAL_TOPIC]}
      selectedMetaTopicId={-1}
      selectMetaTopic={noop}
      macros={MACRO_SETS}
      aKeysMetaTopicId={null}
      {...props}
    />,
  );

describe('the Personal meta topic', () => {
  it('the F keys resolve the namespaced set prompts', () => {
    const { container } = renderKeyboard();
    expect(container.querySelector('[data-tip="Check the chips"]')).toBeTruthy();
    expect(container.querySelector('[data-tip="F2: Empty"]')).toBeTruthy();
  })

  it('the M keys show the label, not the namespaced topic', () => {
    const { container } = renderKeyboard();
    expect(container.querySelector('[data-tip="Tech Watch"]')).toBeTruthy();
    expect(container.querySelector('[data-tip="World Desk"]')).toBeTruthy();
    expect(container.querySelector('[data-tip="personal:bob:Tech Watch"]')).toBeNull();
  })

  it('a controlled mapping index lands on the chosen set', () => {
    const { container } = renderKeyboard({ selectedMappingIndex: 1 });
    expect(container.querySelector('[data-tip="World headlines above"]')).toBeTruthy();
    expect(container.querySelector('[data-tip="Check the chips"]')).toBeNull();
  })
})
