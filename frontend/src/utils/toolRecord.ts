/**
 * THE PER-AGENT TOOL RECORD — the readout's pure copy.
 *
 * The backend rolls the per-turn tool numbers up per agent
 * (`AgentResponse.tool_record`); these functions turn that record into the
 * short lines the profile page shows. Pure, so both the list (compact) and the
 * profile detail (full) describe the same numbers the same way.
 *
 * The two absences are kept apart: a turn whose row predates the denominator
 * carries no `tools_offered` (NOT a zero offer), and an agent with no recorded
 * turn has no record at all (the readout renders nothing).
 */

export interface ToolRecord {
  turns: number
  /** Turns whose row carries the tools_offered denominator. */
  turns_offers_recorded: number
  /** Recorded turns where tools were actually offered (tools_offered > 0). */
  turns_offered: number
  calls: number
  blocked: number
  attempts: number
  failures: number
  failures_by_type: Record<string, number>
  failures_unnamed: number
  last_at?: string | null
}

export interface ToolRecordCopy {
  offers: string
  usage: string
  failures: string
  /** The whole sentence, for aria-label. */
  aria: string
}

export const describeToolRecord = (r: ToolRecord): ToolRecordCopy => {
  const unrecorded = Math.max(r.turns - r.turns_offers_recorded, 0)
  const offers =
    r.turns_offers_recorded === 0
      ? 'tools offered: not recorded'
      : unrecorded > 0
        ? `offered on ${r.turns_offered} of ${r.turns_offers_recorded} recorded turns (${unrecorded} not recorded)`
        : `offered on ${r.turns_offered} of ${r.turns} turns`

  const usage = `${r.calls} calls · ${r.blocked} refused`

  const classes = Object.entries(r.failures_by_type ?? {})
    .filter(([, n]) => n > 0)
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
  const parts = classes.map(([cls, n]) => `${cls} ${n}`)
  if (r.failures_unnamed > 0) parts.push(`${r.failures_unnamed} unnamed`)
  const failures =
    r.failures === 0
      ? '0 failures'
      : `${r.failures} ${r.failures === 1 ? 'failure' : 'failures'}: ${parts.join(', ')}`

  const aria = `${r.turns} recorded chat turns — ${offers}; ${usage}; ${failures}`
  return { offers, usage, failures, aria }
}
