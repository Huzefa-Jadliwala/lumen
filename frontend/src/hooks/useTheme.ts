// The theme context: what the user chose and what is shown. Provided by providers/ThemeProvider.tsx.
import { createContext, useContext } from 'react'

export type ThemeChoice = 'light' | 'dark' | 'system'

export type ThemeState = {
  choice: ThemeChoice
  /** What is shown right now, after resolving "system". */
  resolved: 'light' | 'dark'
  setChoice: (choice: ThemeChoice) => void
}

export const ThemeContext = createContext<ThemeState | null>(null)

export function useTheme(): ThemeState {
  const value = useContext(ThemeContext)
  if (!value) throw new Error('useTheme must be used inside <ThemeProvider>')
  return value
}
