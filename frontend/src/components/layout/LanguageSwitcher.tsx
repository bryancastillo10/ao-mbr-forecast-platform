import { ChevronDown, Languages } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { normalizeLanguage } from '@/lib/i18n'

export function LanguageSwitcher() {
  const { t, i18n } = useTranslation()

  return (
    <label className="flex items-center gap-2 text-muted-foreground">
      <Languages className="size-4.5 shrink-0" aria-hidden="true" />
      <span className="sr-only">{t('app.language')}</span>
      <span className="relative">
        <select
          className="cursor-pointer appearance-none rounded-lg border border-input bg-card py-2 pr-8.5 pl-3 text-foreground"
          value={normalizeLanguage(i18n.resolvedLanguage)}
          onChange={(event) => { void i18n.changeLanguage(normalizeLanguage(event.target.value)) }}
        >
          <option value="en" lang="en">English</option>
          <option value="zh-TW" lang="zh-TW">繁體中文</option>
        </select>
        <ChevronDown className="pointer-events-none absolute top-1/2 right-2.5 size-4 -translate-y-1/2" aria-hidden="true" />
      </span>
    </label>
  )
}
