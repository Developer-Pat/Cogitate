/**
 * NavVisitRecorder — feeds the tab's ordered visit stack from the shell.
 *
 * WHY THE SHELL FEEDS IT: the stack must see EVERY in-place navigation — a sidebar link, a
 * command from the box, a row, a page's own link, the browser's back button — not only the
 * box's commands. The shell mounts this once beside `NavSearchHotkey`; it renders nothing.
 *
 * THE ROUTER SAYS WHAT KIND OF ARRIVAL IT WAS (`useNavigationType`, react-router's own record
 * of the action that produced the location):
 *
 *   - `POP`     the browser's back/forward (or `history.go`) moved through history — the
 *               stack's CURSOR follows an adjacent entry (`recordHistoryMove`); it is not a
 *               new visit;
 *   - `REPLACE` the current entry was overwritten in place (`recordReplacedVisit`);
 *   - `PUSH`    (the default, and the initial arrival) a new visit — `recordVisit`.
 *
 * Reading the router's action rather than listening for `popstate` ourselves matters: a flag set
 * by our own `popstate` listener was observed to miss — the browser's back arrived after the
 * router had already re-rendered the shell, and the back was recorded as a fresh visit. The
 * router's action is the authoritative record of what kind of arrival it was.
 *
 * The LABEL is looked up once, at record time, from the command box's own destination map —
 * a page title where the map knows one, nothing when it does not (the path itself stays the
 * label of last resort).
 */

import { useEffect } from 'react'
import { useLocation, useNavigationType } from 'react-router-dom'
import { allDestinations } from '@/services/appNavigation'
import { recordHistoryMove, recordReplacedVisit, recordVisit } from '@/services/navVisitStack'

/**
 * The human name for a visited path, as the app's destination map names it: an exact path
 * (with query — an alias like `/settings?tab=appearance` has its own label) first, then the
 * bare pathname, else nothing.
 */
function visitLabel(to: string, destinations = allDestinations()): string | undefined {
  const exact = destinations.find((d) => d.path === to)
  if (exact) return exact.title
  const bare = to.split('?')[0]
  return destinations.find((d) => d.path === bare)?.title
}

export function NavVisitRecorder() {
  const location = useLocation()
  const navigationType = useNavigationType()
  const to = location.pathname + location.search

  useEffect(() => {
    if (navigationType === 'POP') recordHistoryMove(to, visitLabel(to))
    else if (navigationType === 'REPLACE') recordReplacedVisit(to, visitLabel(to))
    else recordVisit(to, visitLabel(to))
  }, [to, navigationType])

  return null
}

export default NavVisitRecorder
