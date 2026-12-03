import { Waves } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { LanguageSwitcher } from './LanguageSwitcher'
import { ThemeToggle } from './ThemeToggle'

export function AppHeader() {
  const { t } = useTranslation()

  return (
    <header className="flex flex-wrap items-center justify-between gap-5 border-b border-border bg-card p-4 md:px-8 md:py-4.5">
      <div className="flex items-center gap-3 font-semibold">
        <span className="grid place-items-center rounded-lg bg-secondary p-2.5 text-foreground"><Waves className="size-5.5" aria-hidden="true" /></span>
        <span>AO-MBR <span className="ml-1 max-[420px]:ml-0 max-[420px]:block max-[420px]:text-sm">{t('app.name')}</span></span>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <ThemeToggle />
        <LanguageSwitcher />
      </div>
    </header>
  )
}
