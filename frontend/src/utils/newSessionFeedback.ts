/**
 * THE NEW-SESSION FEEDBACK — one definition for the two controls that do the same
 * act: the sidebar's New button and the composer's Toss slot when no session is
 * active (the slot becomes a second New button).
 *
 *   - agent surface with no agent selected: a warning, nothing is created;
 *   - otherwise: run the caller's create action and show the short success toast.
 */

export type NewSessionVariant = 'agent' | 'exa'

interface NewSessionNotifier {
  (notification: {
    type: 'success' | 'warning'
    title: string
    message: string
    duration: number
  }): void
}

export function startNewSession(
  onNewSession: () => void,
  addNotification: NewSessionNotifier,
  options: { variant: NewSessionVariant; hasAgent: boolean; agentName?: string },
): void {
  const { variant, hasAgent, agentName } = options

  if (variant === 'agent' && !hasAgent) {
    addNotification({
      type: 'warning',
      title: 'No Agent Selected',
      message: 'Please select an agent first to create a new session',
      duration: 3000,
    })
    return
  }

  onNewSession()

  addNotification({
    type: 'success',
    title: 'New Session Ready',
    message: variant === 'exa'
      ? 'New Exa chat started — send a message to name it'
      : `Start chatting to save the session with ${agentName}`,
    duration: 2000,
  })
}
