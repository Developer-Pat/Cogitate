/**
 * THE PERSONAL SELECTION MAPPING (Track D, 2026-12-22).
 *
 * The API serves an agent's F-key selection with its meta topics
 * (`personal_selection`). The store prefers it over localStorage.
 * Pin the pure mapper:
 * 1. a personal set -> PERSONAL_META_TOPIC_ID (-1) + the set's mapping index;
 * 2. a DB meta-topic id -> that topic, index 0;
 * 3. a selection naming a set that is not composed -> null (fall back);
 * 4. no selection -> null.
 */
import { describe, it, expect } from 'vitest';
import { applyPersonalSelection, PERSONAL_META_TOPIC_ID } from '../macroSetsStore';

const META_TOPICS = [
  { id: 34, name: 'News Desk', description: '', topic_mappings: [{ topic: 'Desk Actions', slot_start: 'A1' }] },
  {
    id: PERSONAL_META_TOPIC_ID,
    name: 'Personal',
    description: "bob's own macro sets",
    topic_mappings: [
      { topic: 'personal:bob:Tech Watch', slot_start: 'F1', label: 'Tech Watch' },
      { topic: 'personal:bob:World Desk', slot_start: 'F6', label: 'World Desk' },
    ],
  },
];

describe('applyPersonalSelection', () => {
  it('maps a personal set to the Personal topic and its mapping index', () => {
    const applied = applyPersonalSelection(META_TOPICS, {
      meta_topic_id: -1,
      set: 'World Desk',
    });
    expect(applied).toEqual({ selectedId: PERSONAL_META_TOPIC_ID, mappingIndex: 1 });
  });

  it('maps a DB meta-topic pick to that topic at index 0', () => {
    const applied = applyPersonalSelection(META_TOPICS, { meta_topic_id: 34, set: null });
    expect(applied).toEqual({ selectedId: 34, mappingIndex: 0 });
  });

  it('carries the shared topic M-key pick back on reload', () => {
    const picked = applyPersonalSelection(META_TOPICS, {
      meta_topic_id: 34,
      set: null,
      mapping_index: 2,
    });
    expect(picked).toEqual({ selectedId: 34, mappingIndex: 2 });
    // an old file without the key, or a bad value, lands on M1
    expect(applyPersonalSelection(META_TOPICS, { meta_topic_id: 34, set: null })).toEqual({
      selectedId: 34,
      mappingIndex: 0,
    });
    expect(
      applyPersonalSelection(META_TOPICS, { meta_topic_id: 34, set: null, mapping_index: -3 }),
    ).toEqual({ selectedId: 34, mappingIndex: 0 });
  });

  it('a set that is not composed falls back (null)', () => {
    expect(applyPersonalSelection(META_TOPICS, { meta_topic_id: -1, set: 'Gone' })).toBeNull();
    // Personal is not in the list at all
    const dbOnly = META_TOPICS.filter((mt) => mt.id !== PERSONAL_META_TOPIC_ID);
    expect(applyPersonalSelection(dbOnly, { meta_topic_id: -1, set: 'Tech Watch' })).toBeNull();
  });

  it('no selection is nothing', () => {
    expect(applyPersonalSelection(META_TOPICS, null)).toBeNull();
    expect(applyPersonalSelection(META_TOPICS, undefined)).toBeNull();
    expect(applyPersonalSelection(META_TOPICS, { meta_topic_id: 999, set: null })).toBeNull();
  });
});
