/**
 * The team filter's rules (2026-12-29, the team at install) — pure functions:
 *  - "All Agents" ('' / null) shows every agent;
 *  - an EMPTY team shows NO agents (the old `size === 0 → all` could not tell the two apart);
 *  - until the membership loaded for the chosen team, nothing is filtered;
 *  - a selected agent outside the chosen team is flagged for clearing.
 */
import { describe, it, expect } from 'vitest'
import { filterAgentsByTeam, selectedAgentOutsideTeam } from '../teamAgents'

const agents = [{ id: '2', name: 'Bob' }, { id: '3', name: 'Lois' }]

describe('filterAgentsByTeam', () => {
  it('shows every agent for All Agents (the empty-string sentinel) and for no choice yet', () => {
    expect(filterAgentsByTeam(agents, '', 't1', new Set(['2']))).toEqual(agents)
    expect(filterAgentsByTeam(agents, null, null, new Set())).toEqual(agents)
  })

  it('shows only the team members when a team is chosen', () => {
    expect(filterAgentsByTeam(agents, 't1', 't1', new Set(['2']))).toEqual([agents[0]])
  })

  it('shows NO agents for a team with no members', () => {
    expect(filterAgentsByTeam(agents, 't-empty', 't-empty', new Set())).toEqual([])
  })

  it('does not filter while the membership belongs to another team (loading)', () => {
    expect(filterAgentsByTeam(agents, 't2', 't1', new Set(['2']))).toEqual(agents)
    expect(filterAgentsByTeam(agents, 't2', null, new Set())).toEqual(agents)
  })
})

describe('selectedAgentOutsideTeam', () => {
  it('is false with no selection, no team, or before the load', () => {
    expect(selectedAgentOutsideTeam(null, 't1', 't1', new Set(['2']))).toBe(false)
    expect(selectedAgentOutsideTeam('2', '', 't1', new Set(['2']))).toBe(false)
    expect(selectedAgentOutsideTeam('2', 't1', 't2', new Set(['3']))).toBe(false)
  })

  it('is true only when the loaded team does not hold the selected agent', () => {
    expect(selectedAgentOutsideTeam('2', 't1', 't1', new Set(['3']))).toBe(true)
    expect(selectedAgentOutsideTeam('2', 't1', 't1', new Set(['2']))).toBe(false)
  })
})
