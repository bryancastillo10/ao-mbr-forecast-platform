import { useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { ApiError } from '@/lib/api/client'
import { getParameters, type Selection } from '@/features/data/api/extractions'
import { RawDatasetSelection } from '../components/RawDatasetSelection'
import { RawDatasetProgress } from '../components/RawDatasetProgress'
import { usePreparationStore } from '@/lib/zustand/preparation-store'

const inputClass = 'min-h-11 w-full rounded-lg border border-input bg-background px-3 py-2 disabled:opacity-60'

export function PreparationPage() {
  const { t } = useTranslation()
  const [connection, setConnection] = useState('')
  const [mapping, setMapping] = useState('')
  const [revision, setRevision] = useState('1')
  const [selected, setSelected] = useState<Selection | null>(null)
  const run = usePreparationStore((state) => state.run)
  const reset = usePreparationStore((state) => state.reset)
  const busy = run !== null && run.status !== 'completed' && run.status !== 'failed'
  const catalog = useQuery({
    queryKey: ['parameters', selected],
    queryFn: ({ signal }) => getParameters(selected!, signal),
    enabled: selected !== null,
  })

  function loadCatalog(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (catalog.isFetching || busy) return
    reset()
    const next = { connection_id: connection.trim(), mapping_id: mapping.trim(), mapping_revision: revision.trim() }
    if (JSON.stringify(next) === JSON.stringify(selected)) void catalog.refetch()
    else setSelected(next)
  }

  return (
    <div className="grid gap-7">
      <div className="grid gap-2">
        <h1>{t('nav.preparation')}</h1>
        <p className="text-muted-foreground">{t('preparation.description')}</p>
      </div>
      <Card className="grid gap-4" aria-labelledby="preparation-source-title">
        <h2 id="preparation-source-title">{t('preparation.sourceTitle')}</h2>
        <p id="preparation-source-help" className="text-sm text-muted-foreground">{t('preparation.sourceHelp')}</p>
        <form onSubmit={loadCatalog} aria-busy={catalog.isFetching} aria-describedby="preparation-source-help">
          <fieldset disabled={catalog.isFetching || busy} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <label className="grid gap-2">{t('connection.profile')}
              <input className={inputClass} value={connection} pattern="[a-z0-9][a-z0-9_-]{0,63}" maxLength={64} required autoComplete="off" spellCheck={false}
                onChange={(event) => { reset(); setConnection(event.target.value); setSelected(null) }} />
            </label>
            <label className="grid gap-2">{t('extraction.mapping')}
              <input className={inputClass} value={mapping} pattern="[A-Za-z0-9][A-Za-z0-9_-]{0,63}" maxLength={64} required autoComplete="off" spellCheck={false}
                onChange={(event) => { reset(); setMapping(event.target.value); setSelected(null) }} />
            </label>
            <label className="grid gap-2">{t('extraction.revision')}
              <input className={inputClass} value={revision} pattern="[A-Za-z0-9][A-Za-z0-9_-]{0,63}" maxLength={64} required autoComplete="off" spellCheck={false}
                onChange={(event) => { reset(); setRevision(event.target.value); setSelected(null) }} />
            </label>
            <Button type="submit" className="justify-self-start">{t(catalog.isFetching ? 'extraction.loading' : 'extraction.load')}</Button>
          </fieldset>
        </form>
        {catalog.isFetching && <p role="status">{t('extraction.loading')}</p>}
        {catalog.isError && <p role="alert" className="text-destructive">{t(`extraction.errors.${catalog.error instanceof ApiError ? catalog.error.code : 'network_error'}`, { defaultValue: t('extraction.errors.unknown') })}</p>}
        {!selected && <p className="text-sm text-muted-foreground">{t('preparation.empty')}</p>}
      </Card>
      {catalog.data && selected && <RawDatasetSelection
        key={JSON.stringify([selected, catalog.data.mapping_hash, catalog.data.parameters])}
        catalog={catalog.data}
        disabled={busy || catalog.isFetching || catalog.isError}
      />}
      <RawDatasetProgress />
    </div>
  )
}
