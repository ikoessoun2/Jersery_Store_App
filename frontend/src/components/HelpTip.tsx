import { CircleHelp } from 'lucide-react'
import { useId, useState } from 'react'

/** Offer short, optional guidance that also works with touch and keyboard. */
export default function HelpTip({ label, children }: { label: string; children: string }) {
  const id = useId()
  const [open, setOpen] = useState(false)
  return <span className="help-tip" onKeyDown={(event) => {
    if (event.key === 'Escape') { event.stopPropagation(); setOpen(false) }
  }}>
    <button type="button" className="help-button" aria-label={`Help with ${label}`}
      aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
      <CircleHelp size={16} aria-hidden="true" />
    </button>
    {open && <span id={id} role="note" className="help-bubble">{children}</span>}
  </span>
}
