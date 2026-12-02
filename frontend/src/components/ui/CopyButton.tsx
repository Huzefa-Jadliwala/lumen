// A button that copies text to the clipboard and says "Copied" for a moment.
import { Check, Copy } from 'lucide-react'
import { useState } from 'react'
import { Button } from './Button'
import type { ButtonVariant } from './buttonStyles'

/** How long "Copied" stays before the button reads its label again. */
const COPIED_FEEDBACK_MS = 1500

type Props = { text: string; label?: string; variant?: ButtonVariant; className?: string }

export function CopyButton({ text, label = 'Copy', variant = 'secondary', className }: Props) {
  const [copied, setCopied] = useState(false)

  const copy = async () => {
    await navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), COPIED_FEEDBACK_MS)
  }

  return (
    <Button variant={variant} size="sm" onClick={copy} icon={copied ? <Check size={14} /> : <Copy size={14} />} className={className}>
      {copied ? 'Copied' : label}
    </Button>
  )
}
