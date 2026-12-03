import { Database, FlaskConical, type LucideIcon } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Card } from '@/components/ui/card'

function EmptyActivity({ id, title, message, description, icon: Icon }: {
  id: string
  title: string
  message: string
  description: string
  icon: LucideIcon
}) {
  return (
    <Card aria-labelledby={id}>
      <h2 id={id}>{title}</h2>
      <div className="grid gap-1.5 pt-6 pb-2">
        <Icon className="mb-1 size-4.5 shrink-0 text-muted-foreground" aria-hidden="true" />
        <p>{message}</p>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>
    </Card>
  )
}

export function RecentActivity() {
  const { t } = useTranslation()

  return (
    <div className="grid gap-5 sm:grid-cols-2">
      <EmptyActivity id="recent-datasets-title" title={t('recent.datasets')} message={t('recent.noData')} description={t('recent.dataDescription')} icon={Database} />
      <EmptyActivity id="recent-experiments-title" title={t('recent.experiments')} message={t('recent.noRuns')} description={t('recent.runDescription')} icon={FlaskConical} />
    </div>
  )
}
