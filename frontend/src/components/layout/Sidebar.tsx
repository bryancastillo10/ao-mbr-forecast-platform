import { ChartNoAxesCombined, Database, FlaskConical, History, LayoutDashboard, SlidersHorizontal } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useWorkbenchStore, type Workspace } from '@/lib/zustand/workbench-store'

const items = [
  { id: 'overview', icon: LayoutDashboard },
  { id: 'data', icon: Database },
  { id: 'preparation', icon: SlidersHorizontal },
  { id: 'experiments', icon: FlaskConical },
  { id: 'predictions', icon: ChartNoAxesCombined },
  { id: 'history', icon: History },
] satisfies { id: Workspace; icon: typeof Database }[]

export function Sidebar() {
  const { t } = useTranslation()
  const workspace = useWorkbenchStore((state) => state.workspace)
  const setWorkspace = useWorkbenchStore((state) => state.setWorkspace)

  return (
    <nav className="border-b border-border bg-card p-2.5 md:border-r md:border-b-0 md:px-3.5 md:py-7" aria-label={t('app.navigation')}>
      <p className="mb-3 hidden px-3 text-xs font-semibold tracking-wider text-muted-foreground uppercase md:block">{t('app.workflow')}</p>
      <ul className="flex list-none flex-wrap gap-1 md:grid md:gap-1.5">
        {items.map(({ id, icon: Icon }) => (
          <li key={id}>
            <button
              type="button"
              className="flex min-h-11 w-full items-center gap-2.5 rounded-lg p-2.5 text-left text-sm text-muted-foreground hover:bg-muted hover:text-foreground aria-[current=page]:bg-accent aria-[current=page]:font-semibold aria-[current=page]:text-accent-foreground md:p-3"
              aria-current={workspace === id ? 'page' : undefined}
              onClick={() => setWorkspace(id)}
            >
              <Icon className="size-4.5 shrink-0" aria-hidden="true" /><span>{t(`nav.${id}`)}</span>
            </button>
          </li>
        ))}
      </ul>
    </nav>
  )
}
