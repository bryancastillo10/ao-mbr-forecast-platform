import { Moon, Sun } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useThemeStore } from '@/lib/zustand/theme-store'

export function ThemeToggle() {
  const { t } = useTranslation()
  const isDarkMode = useThemeStore((state) => state.isDarkMode)
  const toggleDarkMode = useThemeStore((state) => state.toggleDarkMode)

  return (
    <button
      type="button"
      aria-label={t('theme.darkMode')}
      title={t('theme.darkMode')}
      aria-pressed={isDarkMode}
      onClick={toggleDarkMode}
      className="group grid size-11 shrink-0 place-items-center rounded-lg border border-input bg-card text-foreground hover:bg-muted aria-pressed:bg-secondary"
    >
      <Sun
        className="col-start-1 row-start-1 size-5 rotate-0 scale-100 opacity-100 transition-[transform,opacity] duration-300 ease-in-out group-aria-pressed:rotate-90 group-aria-pressed:scale-0 group-aria-pressed:opacity-0 motion-reduce:transition-none"
        aria-hidden="true"
      />
      <Moon
        className="col-start-1 row-start-1 size-5 -rotate-90 scale-0 opacity-0 transition-[transform,opacity] duration-300 ease-in-out group-aria-pressed:rotate-0 group-aria-pressed:scale-100 group-aria-pressed:opacity-100 motion-reduce:transition-none"
        aria-hidden="true"
      />
    </button>
  )
}
