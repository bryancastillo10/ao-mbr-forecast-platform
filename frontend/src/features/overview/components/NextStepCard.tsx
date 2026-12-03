import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { useWorkbenchStore } from '@/lib/zustand/workbench-store'

export function NextStepCard() {
  const { t } = useTranslation()
  const setWorkspace = useWorkbenchStore((state) => state.setWorkspace)

  return (
    <Card className="flex flex-col gap-4 sm:grid sm:grid-cols-2 sm:items-start xl:flex xl:items-stretch" aria-labelledby="next-step-title">
      <div>
        <p className="text-xs font-semibold tracking-wider text-muted-foreground uppercase">{t('next.eyebrow')}</p>
        <h2 id="next-step-title" className="mt-1.5">{t('next.title')}</h2>
      </div>
      <p className="text-muted-foreground">{t('next.description')}</p>
      <Button className="sm:col-start-1" onClick={() => setWorkspace('data')}>{t('next.action')}</Button>
      <dl className="grid gap-3 border-t border-border pt-4 text-sm text-muted-foreground sm:col-start-2 sm:row-span-3 sm:row-start-1 sm:border-t-0 sm:border-l sm:pt-0 sm:pl-5 xl:border-t xl:border-l-0 xl:pt-4 xl:pl-0 [&>div]:flex [&>div]:items-baseline [&>div]:justify-between [&>div]:gap-3 [&_dd]:text-right">
        <div><dt>{t('next.plant')}</dt><dd>{t('next.unset')}</dd></div>
        <div><dt>{t('next.dataset')}</dt><dd>{t('next.none')}</dd></div>
        <div><dt>{t('next.model')}</dt><dd>{t('next.none')}</dd></div>
      </dl>
    </Card>
  )
}
