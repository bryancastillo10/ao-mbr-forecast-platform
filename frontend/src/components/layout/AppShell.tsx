import { useEffect, useRef, type ReactNode } from 'react'
import { HardDrive } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useWorkbenchStore } from '@/lib/zustand/workbench-store'
import { AppHeader } from './AppHeader'
import { Sidebar } from './Sidebar'

export function AppShell({ children }: { children: ReactNode }) {
  const { t } = useTranslation()
  const workspace = useWorkbenchStore((state) => state.workspace)
  const mainRef = useRef<HTMLElement>(null)
  const previousWorkspace = useRef(workspace)

  useEffect(() => {
    if (previousWorkspace.current !== workspace) mainRef.current?.focus()
    previousWorkspace.current = workspace
  }, [workspace])

  return (
    <div className="min-h-svh">
      <a className="absolute top-2 left-2 z-10 -translate-y-[200%] rounded-lg border border-border bg-card p-3 text-foreground focus:translate-y-0" href="#main-content">{t('app.skip')}</a>
      <AppHeader />
      <div className="grid min-h-[calc(100svh-5rem)] md:grid-cols-[10.75rem_minmax(0,1fr)] xl:grid-cols-[12.5rem_minmax(0,1fr)]">
        <Sidebar />
        <div className="mx-auto flex w-full min-w-0 max-w-[100rem] flex-col">
          <main id="main-content" ref={mainRef} tabIndex={-1} className="flex-1 px-4 py-5 focus:not-focus-visible:outline-none md:p-8">{children}</main>
          <footer className="flex flex-wrap items-center gap-2 px-4 pb-5 text-xs text-muted-foreground md:px-8 md:pb-6">
            <HardDrive className="size-4.5 shrink-0" aria-hidden="true" />
            <span>{t('app.local')}</span><span aria-hidden="true">·</span><span>{t('app.readOnly')}</span>
          </footer>
        </div>
      </div>
    </div>
  )
}
