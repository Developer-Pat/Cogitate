import { getInstanceNumber } from '@/utils/agentNameUtils'

/**
 * The instance badge — the clone's number printed on its avatar.
 *
 * The clone ruling keeps the parent's face (an instance of Bob looks like Bob), so two
 * open Bobs look identical; the instance marker lives in the NAME (`Bob-2`, the lowest
 * free n from 2 — lineage is deferred, so nothing else records it). This puts that
 * number on the avatar's bottom-right corner so the two are told apart at a glance
 * without reading the name.
 *
 * Renders nothing for a base character. Absolutely positioned, so the avatar's wrapper
 * must be `relative`.
 */

interface InstanceBadgeProps {
  /** The agent's name — the clone marker on it is what the badge shows. */
  name: string
  /** The avatar under it: `xs` for a 24px avatar (w-6), `sm` for 32–40px (w-8/w-10), `md` for 48px (w-12). */
  size?: 'xs' | 'sm' | 'md'
}

const DIMENSIONS: Record<NonNullable<InstanceBadgeProps['size']>, string> = {
  xs: 'w-3.5 h-3.5 text-[9px]',
  sm: 'w-4 h-4 text-[10px]',
  md: 'w-5 h-5 text-xs',
}

export default function InstanceBadge({ name, size = 'sm' }: InstanceBadgeProps) {
  const number = getInstanceNumber(name)
  if (number === null) return null

  const tip = `Instance ${number}`
  return (
    <span
      className={`tooltip tooltip-top absolute -bottom-0.5 -right-0.5 z-10 ${DIMENSIONS[size]} rounded-full bg-primary text-primary-content ring-2 ring-base-100 flex items-center justify-center font-semibold leading-none`}
      data-tip={tip}
      aria-label={tip}
    >
      {number}
    </span>
  )
}
