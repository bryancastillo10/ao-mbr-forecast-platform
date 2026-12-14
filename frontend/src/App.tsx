import { useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { AppShell } from '@/components/layout/AppShell'
import { Toaster } from '@/components/ui/Toaster'
import { DataPage } from '@/features/data/pages/DataPage'
import { ExperimentsPage } from '@/features/experiments/pages/ExperimentsPage'
import { HistoryPage } from '@/features/history/pages/HistoryPage'
import { OverviewPage } from '@/features/overview/pages/OverviewPage'
import { PredictionsPage } from '@/features/predictions/pages/PredictionsPage'
import { PreparationPage } from '@/features/preparation/pages/PreparationPage'
import { useWorkbenchStore, type Workspace } from '@/lib/zustand/workbench-store'
import { normalizeLanguage } from '@/lib/i18n'
import { useThemeStore } from '@/lib/zustand/theme-store'

const workspacePages = {
  overview: OverviewPage,
  data: DataPage,
  preparation: PreparationPage,
  experiments: ExperimentsPage,
  predictions: PredictionsPage,
  history: HistoryPage,
} satisfies Record<Workspace, typeof OverviewPage>

export default function App() {
  const { t, i18n } = useTranslation()
  const workspace = useWorkbenchStore((state) => state.workspace)
  const isDarkMode = useThemeStore((state) => state.isDarkMode)
  const Page = workspacePages[workspace]

  useEffect(() => {
    document.documentElement.classList.toggle('dark', isDarkMode)
  }, [isDarkMode])

  useEffect(() => {
    document.documentElement.lang = normalizeLanguage(i18n.resolvedLanguage)
    document.title = t('app.title')
  }, [i18n.resolvedLanguage, t])

  return (
    <AppShell>
      <Page />
      <Toaster />
    </AppShell>
  )
}
