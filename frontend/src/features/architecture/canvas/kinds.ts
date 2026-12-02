import type { Kind } from './types'

/** Colour and legend label per kind of box. */
export const KIND_STYLE: Record<Kind, { box: string; label: string; swatch: string }> = {
  ai: { box: 'border-brand bg-brand-soft', label: 'AI call (Gemini)', swatch: 'var(--brand)' },
  code: { box: 'border-line bg-panel', label: 'Code', swatch: 'var(--muted)' },
  data: { box: 'border-ok bg-ok/10', label: 'Data store', swatch: 'var(--ok)' },
  ui: { box: 'border-ink/30 bg-hover', label: 'User interface', swatch: 'var(--ink)' },
  external: { box: 'border-dashed border-muted bg-panel', label: 'Outside service', swatch: 'var(--line)' },
  warn: { box: 'border-warn bg-warn/10', label: 'Stop / problem reported', swatch: 'var(--warn)' },
  ok: { box: 'border-ok bg-ok/15', label: 'Success', swatch: 'var(--ok)' },
}
