import { useTranslation } from 'react-i18next'
import { NextStepCard } from '@/features/overview/components/NextStepCard'
import { ProcessDiagram } from '@/features/overview/components/ProcessDiagram'
import { RecentActivity } from '@/features/overview/components/RecentActivity'
import { WorkflowSteps } from '@/features/overview/components/WorkflowSteps'

export function OverviewPage() {
  const { t } = useTranslation()

  return (
    <div className="grid gap-7">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div><h1>{t('nav.overview')}</h1><p className="mt-1.5 text-muted-foreground">{t('overview.subtitle')}</p></div>
        <span className="rounded-full border border-border px-2.5 py-1.5 text-xs text-muted-foreground">{t('app.prototype')} · {t('overview.firstVisit')}</span>
      </div>
      <WorkflowSteps />
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_17rem]"><ProcessDiagram /><NextStepCard /></div>
      <RecentActivity />
    </div>
  )
}
