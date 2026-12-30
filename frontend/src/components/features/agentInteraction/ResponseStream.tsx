/**
 * ResponseStream — the message LIST: the scrolling container, the auto-scroll,
 * the mermaid pass, the fold-hover delegation, and the empty state.
 *
 * The per-message markup lives in MessageBubble (the streaming-perf arc,
 * Phase B extraction). This component keeps only what is genuinely list-level:
 * the scroll ref and behaviour, the TTS subscription that feeds every bubble's
 * speak controls, the settings read, the mermaid effects, and the memo
 * comparator that protects the whole tree.
 */
import { useState, useEffect, useRef, memo } from 'react'
import { ArrowDown } from 'lucide-react'
import mermaid from 'mermaid'
import type { ResponseStreamProps } from '@/types/agentInteraction'
import type { ChatAutoScroll } from '@/types/settings'
import type { CognitiveState } from '@/services/domain/StreamingService'
import { ttsService } from '@/services/ttsService'
import { useSettingsStore } from '@/stores/settingsStore'
import { frontendLoggingService } from '@/services/frontendLoggingService'
import Tooltip from '@/components/ui/Tooltip'
import MessageBubble from './MessageBubble'

mermaid.initialize({ startOnLoad: false, theme: 'dark' })

const ResponseStream = ({
  messages,
  isStreaming,
  onExaApproval,
  theaterMode = false,
  cognitiveState,
  hasSession = false,
  agentPortraitUrl,
  agentName,
  agentDescription,
}: ResponseStreamProps & { theaterMode?: boolean; cognitiveState?: CognitiveState }) => {
  const showPipelineIndicators = useSettingsStore((s) => s.settings.general.showPipelineIndicators)
  // THE AUTO-SCROLL MODE (2026-12-21, the user's ask — the view jumped to the end
  // while an answer streamed): Settings → Appearance.
  //   'onDemand' (default) — a stream never chases the tail by itself. A newly
  //     appended message jumps the view to it while the reader is at the bottom (so a
  //     sent message and the answer's first line are seen), but that jump does NOT
  //     arm following. The tail is followed only once the reader scrolls to the
  //     bottom themselves (or presses Latest), and stops when they scroll away. The
  //     arm RESETS when the next turn starts (a new user message), so every answer
  //     opens at its first line.
  //   'always' — pin to the bottom on every update, even when scrolled away.
  //   'off' — never move the view.
  const chatAutoScroll: ChatAutoScroll = useSettingsStore(
    (s) => s.settings?.appearance?.chatAutoScroll ?? 'onDemand',
  )
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const [atBottom, setAtBottom] = useState(true)
  // THE ARM (onDemand): true once the reader has scrolled to the bottom this turn.
  const [following, setFollowing] = useState(false)
  // Set when a programmatic jump may make the scroll handler think the reader asked
  // to follow — the jump's own at-bottom event is swallowed once.
  const suppressArmRef = useRef(false)
  // The message count the last effect run saw: an increase is an APPENDED message (a
  // new message arrived), the same count is a STREAMING update (text grew in place).
  const prevCountRef = useRef(0)
  // THE SPEAK STATE (2026-08-30, the _24 P1 build; 2026-09-04, the
  // chat-audio rework P3): the SERVICE owns the playback — this
  // component subscribes to the state and hands it to each bubble,
  // which renders the controls on the matching message. No private state.
  const [speakState, setSpeakState] = useState(ttsService.state)
  useEffect(() => ttsService.subscribe(setSpeakState), [])

  // The speech must stop when the page unmounts (the queue is global
  // to the page — no zombie voices).
  useEffect(() => () => ttsService.cancel(), [])

  // Auto-scroll, as far as the setting allows (see the mode note above).
  useEffect(() => {
    const prevCount = prevCountRef.current
    prevCountRef.current = messages.length
    const grew = messages.length > prevCount

    // THE NEXT TURN STARTS UNARMED: a newly appended user message resets the follow.
    let armedNow = following
    if (grew && messages.slice(prevCount).some((m) => m.role === 'user')) {
      armedNow = false
      setFollowing(false)
    }

    if (!messagesEndRef.current) return
    // Scroll the messages container, not the entire page
    const scroller = messagesEndRef.current.closest('.overflow-y-auto')
    if (!scroller) return

    let scroll = false
    let suppress = false
    if (chatAutoScroll === 'always') {
      scroll = true
    } else if (chatAutoScroll === 'onDemand') {
      if (grew) {
        // a new message: jump to it, but only while the reader is at the bottom —
        // reading earlier messages is not interrupted
        scroll = atBottom
        suppress = !armedNow
      } else {
        // a streaming update: follow only when the reader asked to
        scroll = armedNow
      }
    }
    if (!scroll) return
    const before = scroller.scrollTop
    scroller.scrollTop = scroller.scrollHeight
    // only an actual move fires a scroll event; a no-op jump needs no suppression
    suppressArmRef.current = suppress && scroller.scrollTop !== before
  }, [messages, chatAutoScroll, following, atBottom])

  // Render mermaid diagrams when streaming completes
  useEffect(() => {
    if (!isStreaming) {
      const renderMermaid = async () => {
        try {
          frontendLoggingService.debug('ResponseStream:mermaid', 'Rendering mermaid diagrams...')
          await mermaid.run()
          frontendLoggingService.info('ResponseStream:mermaid', 'Mermaid diagrams rendered successfully')
        } catch (error) {
          frontendLoggingService.error('ResponseStream:mermaid', 'Error rendering mermaid diagram', error)
        }
      }
      // Add a small delay to ensure DOM is fully updated
      const timer = setTimeout(renderMermaid, 100)
      return () => clearTimeout(timer)
    }
  }, [isStreaming])

  // Re-render mermaid diagrams when messages change (for new diagrams)
  useEffect(() => {
    if (!isStreaming && messages.length > 0) {
      const renderMermaid = async () => {
        try {
          // Check if there are any unrendered mermaid divs
          const mermaidDivs = document.querySelectorAll('.mermaid')
          if (mermaidDivs.length > 0) {
            frontendLoggingService.debug('ResponseStream:mermaid', `Found ${mermaidDivs.length} mermaid diagram(s), rendering...`)
            await mermaid.run()
            frontendLoggingService.info('ResponseStream:mermaid', 'Mermaid diagrams re-rendered successfully')
          }
        } catch (error) {
          frontendLoggingService.error('ResponseStream:mermaid', 'Error re-rendering mermaid diagram', error)
        }
      }
      // Add a small delay to ensure DOM is fully updated
      const timer = setTimeout(renderMermaid, 100)
      return () => clearTimeout(timer)
    }
  }, [messages, isStreaming])

  const handleScroll = (e: React.UIEvent<HTMLDivElement>) => {
    const { scrollTop, scrollHeight, clientHeight } = e.currentTarget
    const isAtBottom = scrollHeight - scrollTop <= clientHeight + 50
    setAtBottom(isAtBottom)
    if (chatAutoScroll !== 'onDemand') return
    // THE JUMP'S OWN LANDING IS NOT A REQUEST TO FOLLOW: an unarmed append jump ends
    // at the bottom, and the scroll event it fires must not arm the follow — or the
    // tail chase would be back through the side door.
    if (suppressArmRef.current && isAtBottom) {
      suppressArmRef.current = false
      return
    }
    suppressArmRef.current = false
    // scrolling to the bottom asks to follow the live tail; scrolling away stops it
    setFollowing(isAtBottom)
  }

  // THE LATEST CHIP (2026-12-21): the explicit "on demand" gesture — jump to the newest
  // content and arm the live follow. Shown while the reader is away from the bottom.
  const jumpToLatest = () => {
    suppressArmRef.current = false
    const scroller = messagesEndRef.current?.closest('.overflow-y-auto')
    if (scroller) scroller.scrollTop = scroller.scrollHeight
    setFollowing(true)
  }

  // THE GHOST MODE (2026-09-01, the user's ask — the try-on-the-
  // bubbles-first): read at the TOP LEVEL — a hook inside the
  // getBubbleClass function violated the Rules of Hooks (the hook
  // order jittered with the conditional calls — React's warning).
  // It is passed DOWN to each bubble so there is one subscription,
  // not one per message.
  const ghostBubbles = useSettingsStore((s) => s.settings?.appearance?.chatBubbleGhost)

  // THE 1.5-SECOND HOVER-EXPAND (2026-09-01, the user's ask — 'if
  // you hover over a collapsed bubble for 2 seconds it expands.
  // Let's try it'): hovering a COLLAPSED fold's summary expands it
  // after a DELIBERATE pause — the accidental passes do nothing.
  // THE TIMER IS 1500 ms (the value the test pins: 1499 stays shut,
  // 1500 opens) even though the ask and the older comment said "2
  // seconds" — corrected here to match the code.
  //
  // It is DELEGATED at the container (onMouseOver on the scroll div)
  // rather than bound per bubble: one handler, one timer, no matter
  // how many folds are on screen. The timer refs live at the top
  // level (the stable hook order).
  const foldHoverTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const hoveredFoldRef = useRef<HTMLDetailsElement | null>(null)

  const handleFoldHoverStart = (e: React.MouseEvent<HTMLDivElement>) => {
    const target = e.target as HTMLElement
    const details = target.closest('details.report-fold') as HTMLDetailsElement | null
    if (!details || details.open) return
    // only the collapsed fold's VISIBLE part (its summary) arms the timer
    const summary = details.querySelector('summary')
    if (!summary || !summary.contains(target)) return
    if (hoveredFoldRef.current === details && foldHoverTimer.current) return
    clearFoldHover()
    foldHoverTimer.current = setTimeout(() => {
      details.open = true
      foldHoverTimer.current = null
      hoveredFoldRef.current = null
    }, 1500)
    hoveredFoldRef.current = details
  }

  const clearFoldHover = () => {
    if (foldHoverTimer.current) {
      clearTimeout(foldHoverTimer.current)
      foldHoverTimer.current = null
    }
    hoveredFoldRef.current = null
  }

  // the unmount cleanup — the hover timer must not fire after the
  // fold's gone
  useEffect(() => clearFoldHover, [])

  return (
    <div className="relative flex flex-col min-h-0 h-full bg-base-100">
      {/* Messages Container */}
      <div
        className={`flex-1 overflow-y-auto px-6 space-y-4 messages-container ${
          theaterMode ? 'py-2' : 'py-4'
        }`}
        onScroll={handleScroll}
        onMouseOver={handleFoldHoverStart}
        onMouseLeave={clearFoldHover}
      >
          {messages.length === 0 ? (
            <div className="text-center text-readout py-4">
              {agentPortraitUrl && (
                // THE HERO — the empty state's portrait. Hovering it lays the agent's
                // one-line description over the bottom of the image (the Hero's own
                // info; the header portrait hides while this is on screen, so there
                // are never three faces in view).
                <div className="group/hero relative mx-auto mb-2 inline-block">
                  <img
                    src={agentPortraitUrl}
                    alt={agentName ? `${agentName} portrait` : 'Agent portrait'}
                    className="block aspect-square w-[clamp(10rem,30vh,16rem)] rounded-2xl object-cover border border-base-300 shadow-sm"
                  />
                  {agentDescription && (
                    <div className="pointer-events-none absolute inset-x-0 bottom-0 rounded-b-2xl bg-base-100/90 px-3 py-2 text-left text-xs leading-snug text-base-content opacity-0 transition-opacity duration-150 group-hover/hero:opacity-100">
                      {agentDescription}
                    </div>
                  )}
                </div>
              )}
              {agentName && (
                <p className="mb-1 text-lg font-semibold text-base-content">{agentName}</p>
              )}
              <p>
                {hasSession
                  ? 'No messages yet — send a message to get started.'
                  : 'No active session. Press the New button — in the input bar below, or at the top of the open session panel — or select a session from the session panel to get started.'}
              </p>
            </div>
          ) : (
            messages.map((message, index) => {
              // THE LAST MESSAGE OWNS THE PIPELINE INDICATOR, and the
              // cognitiveState is passed ONLY to it — so every other bubble's
              // props stay referentially stable while a stream repaints the
              // state (the streaming-perf arc: this is what makes a memo on the
              // bubble possible).
              const isLast = index === messages.length - 1
              return (
                <MessageBubble
                  key={message.id}
                  message={message}
                  isStreaming={isStreaming}
                  isLast={isLast}
                  cognitiveState={isLast ? cognitiveState : undefined}
                  showPipelineIndicators={showPipelineIndicators}
                  ghostBubbles={ghostBubbles}
                  speakState={speakState}
                  activeKey={ttsService.activeKey}
                  onExaApproval={onExaApproval}
                />
              )
            })
          )}
          
        <div ref={messagesEndRef} />
      </div>

      {/* THE LATEST CHIP — outside the scrolling box so nothing clips it. */}
      {!atBottom && messages.length > 0 && (
        <div className="absolute bottom-3 left-1/2 z-10 -translate-x-1/2">
          <Tooltip content="Jump to the newest content and follow it" position="top">
            <button
              type="button"
              onClick={jumpToLatest}
              className="pill-button pill-button--normal flex items-center gap-1"
              aria-label="Jump to the newest content"
            >
              <ArrowDown size={14} aria-hidden="true" />
              Latest
            </button>
          </Tooltip>
        </div>
      )}
    </div>
  )
}

// Memoize to prevent unnecessary re-renders of the whole LIST.
// The comparator's job is narrow now that the bubbles are their own components:
// it re-renders the list when the messages array changes, when streaming starts
// or stops, when theater mode flips, or when a NEW cognitiveState arrives.
//
// THE MEMO SETTLE (2026-09-02): cognitiveState is the bus pump's output — the
// settle (and the trace events themselves) MUST repaint. Without it the component
// skipped re-renders when ONLY the cognitive state changed (a late
// trace_complete never painted). This is why the comparator compares it at all;
// the test "REPAINTS when a settled cognitiveState arrives late" pins it.
export default memo(ResponseStream, (prevProps, nextProps) => {
  const messagesSame = prevProps.messages === nextProps.messages
  const isStreamingSame = prevProps.isStreaming === nextProps.isStreaming
  const theaterModeSame = prevProps.theaterMode === nextProps.theaterMode
  const cognitiveStateSame = prevProps.cognitiveState === nextProps.cognitiveState
  const hasSessionSame = prevProps.hasSession === nextProps.hasSession

  return messagesSame && isStreamingSame && theaterModeSame && cognitiveStateSame && hasSessionSame
})
