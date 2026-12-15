/**
 * crossTabReloadReceiver — the coordinated reload's receiving half.
 *
 * The frontend mode switch reloads every open tab onto the new build
 * (Phase C): the initiating tab, once it sees the new build serving, publishes
 * a `reload` message on the cross-tab channel and reloads itself; every OTHER
 * tab hears the message and reloads here.
 *
 * BroadcastChannel never delivers to the posting context, so the initiating
 * tab cannot hear its own announcement — there is no loop. The receiving tab
 * reloads AT MOST ONCE per mount: a duplicate message (or a second publisher)
 * must not start a second navigation.
 *
 * BroadcastChannel does not replay, so a tab that was suspended misses the
 * message; CacheBuster's banner is the net for that tab (it re-checks the
 * served entry on focus / visibility).
 */

import { crossTab, type CrossTabMessage } from './crossTab'

/** wire ONCE at the app-boot (App.tsx, beside the notify receiver). */
export function enableCrossTabReloadReceiver(
  reloadPage: () => void = () => window.location.reload(),
): () => void {
  let reloaded = false
  return crossTab.subscribe((msg: CrossTabMessage) => {
    if (msg.type !== 'reload' || reloaded) return
    reloaded = true
    reloadPage()
  })
}
