import { create } from 'zustand'

type ThemeState = {
  isDarkMode: boolean
  setIsDarkMode: (isDarkMode: boolean) => void
  toggleDarkMode: () => void
}

export const useThemeStore = create<ThemeState>((set) => ({
  isDarkMode: false,
  setIsDarkMode: (isDarkMode) => set({ isDarkMode }),
  toggleDarkMode: () => set((state) => ({ isDarkMode: !state.isDarkMode })),
}))
