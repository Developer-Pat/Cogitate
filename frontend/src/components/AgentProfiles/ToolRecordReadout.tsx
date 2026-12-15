import { describeToolRecord, type ToolRecord } from '@/utils/toolRecord'

interface ToolRecordReadoutProps {
  record?: ToolRecord | null
  /** The profile list's one-line form (the detail's card is the default). */
  compact?: boolean
}

/**
 * THE PER-AGENT TOOL RECORD — what this agent did with the tools it was offered.
 *
 * The numbers come from the backend's roll-up (`AgentResponse.tool_record`),
 * read from the saved turns — never computed here. A record with no turns (or no
 * record at all) renders nothing rather than a zero row: "nothing recorded yet"
 * is not "measured zero".
 */
export function ToolRecordReadout({ record, compact = false }: ToolRecordReadoutProps) {
  if (!record || record.turns === 0) return null

  const copy = describeToolRecord(record)
  const lastAt = record.last_at
    ? new Date(record.last_at).toLocaleString([], {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      })
    : null

  if (compact) {
    return (
      <p className="text-xs text-readout" aria-label={`Tool record: ${copy.aria}`}>
        {copy.usage} · {copy.failures}
      </p>
    )
  }

  return (
    <div
      className="mb-4 rounded-lg border border-base-300 p-3"
      aria-label={`Tool record: ${copy.aria}`}
    >
      <div className="text-sm font-semibold mb-1">Tool record</div>
      <div className="text-xs text-readout flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
        <span>
          {record.turns} {record.turns === 1 ? 'chat turn' : 'chat turns'}
        </span>
        <span>·</span>
        <span>{copy.offers}</span>
        <span>·</span>
        <span>{copy.usage}</span>
        <span>·</span>
        <span>{copy.failures}</span>
        {lastAt && (
          <>
            <span>·</span>
            <span>last {lastAt}</span>
          </>
        )}
      </div>
    </div>
  )
}

export default ToolRecordReadout
