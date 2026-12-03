import { Construction } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { useWorkbenchStore, type Workspace } from '@/lib/zustand/workbench-store'

export function WorkspacePlaceholder({ workspace }: { workspace: Exclude<Workspace, 'overview'> }) {
  const { t } = useTranslation()
  const setWorkspace = useWorkbenchStore((state) => state.setWorkspace)

  return (
    <div className="grid gap-7">
      <div className="flex flex-wrap items-center justify-between gap-4"><h1>{t(`nav.${workspace}`)}</h1><span className="rounded-full border border-border px-2.5 py-1.5 text-xs text-muted-foreground">{t('app.prototype')}</span></div>
      <Card className="grid max-w-3xl gap-4" aria-label={t(`nav.${workspace}`)}>
        <Construction className="size-6 text-muted-foreground" aria-hidden="true" />
        <p>{t(`workspace.${workspace}`)}</p>
        <p className="text-muted-foreground">{t('workspace.preview')}</p>
        <Button className="justify-self-start" onClick={() => setWorkspace('overview')}>{t('workspace.back')}</Button>
      </Card>
    </div>
  )
}
