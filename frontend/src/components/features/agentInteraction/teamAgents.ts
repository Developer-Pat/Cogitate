/**
 * The team (agent-typed collection) filter for the Agent Chat page.
 *
 * Two rules the page leans on (ruled 2026-12-29 — the team at install):
 *  - a team with NO agents shows NO agents: an empty team is a real answer, not
 *    "all agents" (the old `size === 0` check could not tell them apart);
 *  - picking a team must not leave an agent outside that team selected in the chip
 *    — the page clears it, so the chip never names an agent the team does not hold.
 *
 * The membership is loaded asynchronously, so `loadedTeamId` says which team the
 * `teamAgentIds` set belongs to: until it matches the chosen team the filter does
 * not hide anything (the list is not known yet).
 */

export interface AgentLike {
  id: string | number
}

/**
 * The agents a team selection shows: every agent for "All Agents" ('' — or no
 * choice yet, null), the team's members when a team is chosen and its membership
 * has loaded (an empty set → no agents).
 */
export function filterAgentsByTeam<T extends AgentLike>(
  agents: T[],
  selectedTeamId: string | null,
  loadedTeamId: string | null,
  teamAgentIds: ReadonlySet<string>,
): T[] {
  if (!selectedTeamId) return agents
  if (loadedTeamId !== selectedTeamId) return agents
  return agents.filter((agent) => teamAgentIds.has(String(agent.id)))
}

/**
 * True when a team is chosen, its membership has loaded, and the selected agent
 * is NOT one of its members — the page clears that selection.
 */
export function selectedAgentOutsideTeam(
  selectedAgentId: string | number | null | undefined,
  selectedTeamId: string | null,
  loadedTeamId: string | null,
  teamAgentIds: ReadonlySet<string>,
): boolean {
  if (selectedAgentId === null || selectedAgentId === undefined || selectedAgentId === '') {
    return false
  }
  if (!selectedTeamId) return false
  if (loadedTeamId !== selectedTeamId) return false
  return !teamAgentIds.has(String(selectedAgentId))
}
