// Cards with `animate-rise` (index.css) appear one after the other instead of all at once.

/** How much later each next card starts its rise animation. */
const STAGGER_MS = 60

/** Inline style for the card at position `index` in a list. */
export const staggerStyle = (index: number) => ({ animationDelay: `${index * STAGGER_MS}ms` })
