// Display formatting in one place, so numbers look the same on every page.

const integer = new Intl.NumberFormat('en-US')

export const formatTokens = (n: number) => integer.format(n)

export function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${Math.round(n / 1024)} KB`
  return `${(n / 1024 / 1024).toFixed(1)} MB`
}

export function formatTime(iso: string): string {
  return new Date(iso).toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}

/** A count with its word: plural(1, 'page') = '1 page', plural(3, 'page') = '3 pages'. */
export function plural(n: number, word: string): string {
  return `${n} ${n === 1 ? word : `${word}s`}`
}
