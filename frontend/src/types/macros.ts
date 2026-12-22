/**
 * Macro system types.
 *
 * SystemMetaTopic / SystemMacroSet were previously exported from a
 * type-only service stub (legacy name). Relocated here during the
 * legacy-name cleanup; the old file was deleted.
 */

export interface SystemMetaTopic {
  id: number;
  name: string;
  slug: string;
  description: string;
  // THE BUILD FIX (2026-08-25, the tsc -b): the runtime rows carry
  // the namespace + the topic_mappings (the JSON column).
  namespace?: string
  // A mapping may carry a display `label` when its `topic` is namespaced
  // (the Personal meta topic's sets: topic `personal:<key>:<topic>`, label the set).
  topic_mappings?: Array<{ topic: string; slot_start: string; label?: string }> | string
}

export interface SystemMacroSet {
  id: number;
  mode_slug: string;
  topic: string;
  name: string;
  description: string;
  is_active: boolean;
  f1_macro?: string;
  f2_macro?: string;
  f3_macro?: string;
  f4_macro?: string;
  f5_macro?: string;
}
