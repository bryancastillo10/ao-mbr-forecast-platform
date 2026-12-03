import { useTranslation } from 'react-i18next'
import { Card } from '@/components/ui/card'
import { normalizeLanguage } from '@/lib/i18n'
import englishDiagram from '@/assets/ao-mbr-en.jpg'
import chineseDiagram from '@/assets/ao-mbr-zh-tw.jpg'

const diagrams = { en: englishDiagram, 'zh-TW': chineseDiagram }

export function ProcessDiagram() {
  const { t, i18n } = useTranslation()

  return (
    <Card aria-labelledby="process-title">
      <h2 id="process-title">{t('process.title')}</h2>
      <p className="mt-1 text-sm text-muted-foreground">{t('process.reference')}</p>
      <figure className="mt-5">
        <img
          className="block h-auto w-full rounded-sm"
          src={diagrams[normalizeLanguage(i18n.resolvedLanguage)]}
          alt={t('process.alt')}
          width={1564}
          height={884}
        />
        <figcaption className="mt-3 text-xs text-muted-foreground">{t('process.static')}</figcaption>
      </figure>
    </Card>
  )
}
