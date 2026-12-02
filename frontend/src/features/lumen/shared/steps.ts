// The four steps of Lumen, in order. Shown by StepStrip on every Lumen screen.
import { paths } from '../../../lib/paths'

export const STEP = { upload: 0, facts: 1, ideas: 2, article: 3 } as const
export type Step = (typeof STEP)[keyof typeof STEP]

/** The label of each step, by its number in STEP. */
export const STEP_LABELS = ['Upload PDFs', 'Review facts', 'Pick an idea', 'Get the article'] as const

/** Where each step leads once a PDF pair exists: new upload, its facts, its ideas. */
export function stepLinks(contextId: string): Partial<Record<Step, string>> {
  return { [STEP.upload]: paths.lumen, [STEP.facts]: paths.facts(contextId), [STEP.ideas]: paths.ideas(contextId) }
}
