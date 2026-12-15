/**
 * The per-agent tool record's copy — the two absences kept apart: an old turn
 * with no denominator is "not recorded" (never a zero offer), and the failure
 * grouping is shown as recorded with unnamed failures counted.
 */
import { describe, it, expect } from 'vitest'
import { describeToolRecord, type ToolRecord } from '../toolRecord'

const base: ToolRecord = {
  turns: 5,
  turns_offers_recorded: 5,
  turns_offered: 3,
  calls: 12,
  blocked: 1,
  attempts: 13,
  failures: 1,
  failures_by_type: { not_found: 1 },
  failures_unnamed: 0,
  last_at: '2026-12-01T10:00:00',
}

describe('describeToolRecord', () => {
  it('states offers over the turns when every turn recorded the denominator', () => {
    expect(describeToolRecord(base).offers).toBe('offered on 3 of 5 turns')
  })

  it('says NOT RECORDED when no turn carries the denominator — never 0 offered', () => {
    const copy = describeToolRecord({ ...base, turns_offers_recorded: 0, turns_offered: 0 })
    expect(copy.offers).toBe('tools offered: not recorded')
    expect(copy.offers).not.toContain('0 of')
  })

  it('names the unrecorded turns when only some carry the denominator', () => {
    const copy = describeToolRecord({
      ...base, turns: 5, turns_offers_recorded: 2, turns_offered: 1,
    })
    expect(copy.offers).toBe('offered on 1 of 2 recorded turns (3 not recorded)')
  })

  it('merges the failure classes, largest first, with unnamed last', () => {
    const copy = describeToolRecord({
      ...base,
      failures: 4,
      failures_by_type: { not_found: 1, HTTPError: 2 },
      failures_unnamed: 1,
    })
    expect(copy.failures).toBe('4 failures: HTTPError 2, not_found 1, 1 unnamed')
  })

  it('uses the singular for one failure and says zero plainly', () => {
    expect(describeToolRecord({ ...base, failures: 1 }).failures).toBe('1 failure: not_found 1')
    expect(describeToolRecord({ ...base, failures: 0, failures_by_type: {} }).failures).toBe(
      '0 failures',
    )
  })

  it('carries calls and refusals in one phrase, and an aria sentence with everything', () => {
    const copy = describeToolRecord(base)
    expect(copy.usage).toBe('12 calls · 1 refused')
    expect(copy.aria).toBe(
      '5 recorded chat turns — offered on 3 of 5 turns; 12 calls · 1 refused; 1 failure: not_found 1',
    )
  })
})
