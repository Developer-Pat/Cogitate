/**
 * AboutModal — the app's about box, opened by the Dashboard's logo.
 *
 * There was no About surface at all: the version sat in the header and nothing said what the
 * thing was. It also carries the wallpapers — four 2560×1600 renders of the mark
 * (`frontend/public/wallpapers/`) that ship with the app.
 *
 * THE TIPS ARE PORTALLED. The shell's panel is a scroll container (`overflow-y: auto`), which
 * makes DaisyUI's `::before` bubble either clipped or — worse — a wider `scrollWidth` for the
 * panel (`wiki/dev-notes/frontend/modal-dialogs.md`). `PortalTooltip` renders into
 * `document.body` at fixed coordinates, so a card's tip neither clips nor widens the panel.
 */
import PortalTooltip from '@/components/ui/PortalTooltip'
import Modal from '@/components/ui/Modal'

interface Wallpaper {
  /** Served from `frontend/public/wallpapers/` — a new file needs no build step. */
  file: string
  name: string
}

const WALLPAPERS: Wallpaper[] = [
  { file: '/wallpapers/emblem-slate.webp', name: 'Slate' },
  { file: '/wallpapers/emblem-glow.webp', name: 'Glow' },
  { file: '/wallpapers/emblem-pendant.webp', name: 'Pendant' },
  { file: '/wallpapers/emblem-night.webp', name: 'Night' },
]

interface AboutModalProps {
  /** The build's version, read by the caller (the header shows the same string). */
  version: string
  onClose: () => void
}

export default function AboutModal({ version, onClose }: AboutModalProps) {
  return (
    <Modal onClose={onClose} label="About Cogitate" width="var(--dialog-width-lg)">
      <div className="flex items-start gap-3">
        <img src="/cogito-logo.svg" alt="" className="h-12 w-12 shrink-0" />
        <div className="min-w-0 flex-1">
          <h2 className="text-lg font-semibold leading-tight">Cogitate™</h2>
          <p className="text-sm text-readout">Training the AI mind by narrowing it.</p>
          <p className="text-xs font-mono text-readout mt-1">v{version} · GPL-2.0</p>
        </div>
        <PortalTooltip content="Close">
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            aria-label="Close"
            onClick={onClose}
          >
            ✕
          </button>
        </PortalTooltip>
      </div>

      <p className="mt-5 text-sm">
        Wallpapers <span className="text-readout">— 2560×1600</span>
      </p>

      <div className="grid grid-cols-2 gap-3 mt-3">
        {WALLPAPERS.map((wallpaper) => (
          <PortalTooltip key={wallpaper.file} content="Open full size">
            <a
              href={wallpaper.file}
              target="_blank"
              rel="noreferrer"
              className="block rounded-lg overflow-hidden border border-base-300 hover:border-primary"
            >
              <img
                src={wallpaper.file}
                alt={`${wallpaper.name} wallpaper`}
                className="block w-full aspect-[16/10] object-cover"
                loading="lazy"
              />
              <div className="px-2 py-1.5 text-sm">{wallpaper.name}</div>
            </a>
          </PortalTooltip>
        ))}
      </div>
    </Modal>
  )
}
