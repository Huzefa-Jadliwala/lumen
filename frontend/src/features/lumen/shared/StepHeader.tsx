import type { ReactNode } from 'react'
import { StepStrip } from './StepStrip'
import { stepLinks, type Step } from './steps'

type Props = {
  title: ReactNode
  /** Full text of the title, shown on hover when it is cut off. */
  titleText: string
  subtitle: ReactNode
  /** The PDF pair this screen belongs to: the earlier steps link to it. */
  contextId: string
  current: Step
  /** Buttons at the right end of the line. */
  actions: ReactNode
}

/** One line on top of steps 2 to 4: what is open, where the user is (the steps are links), and what to do next. */
export function StepHeader({ title, titleText, subtitle, contextId, current, actions }: Props) {
  return (
    <header className="grid items-center gap-3 lg:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)]">
      <div className="min-w-0">
        <h1 className="truncate text-xl font-bold" title={titleText}>
          {title}
        </h1>
        <p className="truncate text-xs text-muted">{subtitle}</p>
      </div>
      <StepStrip current={current} links={stepLinks(contextId)} />
      <div className="flex flex-wrap gap-2 lg:justify-self-end">{actions}</div>
    </header>
  )
}
