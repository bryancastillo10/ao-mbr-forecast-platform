import { lazy, Suspense, useEffect, useRef, useState, type FormEvent } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { DateTimePicker } from '@/components/ui/date-time-picker'
import { ApiError } from '@/lib/api/client'
import { useToast } from '@/lib/zustand/toast-store'
import { getParameters, getJob, submitExtraction, localDatetime, isActiveJob, type Selection } from '../api/extractions'

const ExtractionChart = lazy(() => import('./ExtractionChart').then((module) => ({ default: module.ExtractionChart })))

const inputClass = 'min-h-11 w-full rounded-lg border border-input bg-background px-3 py-2 disabled:opacity-60'
const identifierPattern = '[A-Za-z0-9][A-Za-z0-9_-]{0,63}'

export function ExtractionPanel({ connectionId }: { connectionId: string }) {
  const { t } = useTranslation()
  const notify = useToast((state) => state.notify)
  const [mapping, setMapping] = useState('')
  const [revision, setRevision] = useState('1')
  const [selected, setSelected] = useState<Selection | null>(null)
  const [parameter, setParameter] = useState('')
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [jobId, setJobId] = useState<string | null>(null)
  const [rangeError, setRangeError] = useState(false)
  const [missingDates, setMissingDates] = useState(false)
  const announced = useRef<string | null>(null)
  const message = (error: unknown) => t(`extraction.errors.${error instanceof ApiError ? error.code : 'network_error'}`, { defaultValue: t('extraction.errors.unknown') })
  const catalog = useQuery({
    queryKey: ['parameters', selected],
    queryFn: ({ signal }) => getParameters(selected!, signal),
    enabled: selected !== null,
  })
  const extraction = useMutation({
    mutationFn: submitExtraction,
    onSuccess: (accepted) => {
      setJobId(accepted.job_id)
      notify({ key: 'extraction.accepted' }, 'info')
    },
    onError: (error) => notify({ key: `extraction.errors.${error instanceof ApiError ? error.code : 'network_error'}`, fallbackKey: 'extraction.errors.unknown' }, 'error'),
  })
  const job = useQuery({
    queryKey: ['extraction-job', jobId],
    queryFn: ({ signal }) => getJob(jobId!, signal),
    enabled: jobId !== null,
    staleTime: 0,
    refetchOnReconnect: false,
    refetchInterval: (query) => query.state.status !== 'error' && (!query.state.data || isActiveJob(query.state.data.status)) ? 1000 : false,
  })
  const busy = extraction.isPending || (jobId !== null && (!job.data || isActiveJob(job.data.status)))

  useEffect(() => {
    const data = job.data
    if (!data || isActiveJob(data.status) || announced.current === data.job_id) return
    announced.current = data.job_id
    notify(data.status === 'completed' ? { key: 'extraction.completed' } : {
      key: `extraction.errors.${data.error?.code ?? 'unknown'}`, fallbackKey: 'extraction.errors.unknown',
    }, data.status === 'completed' ? 'success' : 'error')
  }, [job.data, notify])

  function loadCatalog(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setParameter('')
    const next = { connection_id: connectionId, mapping_id: mapping.trim(), mapping_revision: revision.trim() }
    if (JSON.stringify(selected) === JSON.stringify(next)) void catalog.refetch()
    else setSelected(next)
  }
  function extract(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!start || !end) { setMissingDates(true); return }
    setMissingDates(false)
    const from = localDatetime(start), to = localDatetime(end)
    if (from > to) { setRangeError(true); return }
    setRangeError(false)
    if (!busy && selected && catalog.data?.parameters.some((p) => p.parameter_id === parameter)) {
      extraction.mutate({ ...selected, parameter_id: parameter, start: from, end: to })
    }
  }
  const result = job.data?.result

  return (
    <Card className="grid gap-5" aria-labelledby="extraction-title">
      <div><h2 id="extraction-title">{t('extraction.title')}</h2><p className="mt-2 text-muted-foreground">{t('extraction.description')}</p></div>
      <form onSubmit={loadCatalog}>
        <fieldset disabled={busy || catalog.isFetching} className="grid gap-4 sm:grid-cols-2">
          <label className="grid gap-2">{t('extraction.mapping')}<input className={inputClass} value={mapping} pattern={identifierPattern} maxLength={64} required onChange={(event) => { setMapping(event.target.value); setSelected(null); setParameter('') }} /></label>
          <label className="grid gap-2">{t('extraction.revision')}<input className={inputClass} value={revision} pattern={identifierPattern} maxLength={64} required onChange={(event) => { setRevision(event.target.value); setSelected(null); setParameter('') }} /></label>
          <Button type="submit" className="justify-self-start">{t(catalog.isFetching ? 'extraction.loading' : 'extraction.load')}</Button>
        </fieldset>
      </form>
      {catalog.isError && <p role="alert" className="text-destructive">{message(catalog.error)}</p>}
      {catalog.data && selected && <form onSubmit={extract}>
        <fieldset disabled={busy || catalog.isFetching || catalog.isError} className="grid gap-4 sm:grid-cols-2">
          <label className="grid gap-2 sm:col-span-2">{t('extraction.parameter')}
            <select className={inputClass} value={parameter} required onChange={(event) => setParameter(event.target.value)}>
              <option value="">{t('extraction.choose')}</option>
              {catalog.data.parameters.map((p) => <option key={p.parameter_id} value={p.parameter_id}>{p.alias} — {p.description} ({p.unit ?? t('extraction.unspecifiedUnit')})</option>)}
            </select>
          </label>
          <DateTimePicker label={t('extraction.start')} value={start} disabled={busy || catalog.isFetching || catalog.isError} onChange={(value) => { setStart(value); setRangeError(false); setMissingDates(false) }} />
          <DateTimePicker label={t('extraction.end')} value={end} disabled={busy || catalog.isFetching || catalog.isError} onChange={(value) => { setEnd(value); setRangeError(false); setMissingDates(false) }} />
          <p className="text-sm text-muted-foreground sm:col-span-2">{t('extraction.timeHelp')}</p>
          <Button type="submit" className="justify-self-start">{t(extraction.isPending ? 'extraction.submitting' : 'extraction.submit')}</Button>
        </fieldset>
      </form>}
      {rangeError && <p role="alert" className="text-destructive">{t('extraction.rangeError')}</p>}
      {missingDates && <p role="alert" className="text-destructive">{t('dateTime.required')}</p>}
      {extraction.isError && <p role="alert" className="text-destructive">{message(extraction.error)}</p>}
      {jobId && <div className="grid gap-3">
        <p className="break-all text-sm">{t('extraction.jobId')}: {jobId}</p>
        <p role="status">{t(`extraction.status.${job.data?.status ?? 'loading'}`)}</p>
        {job.isError && <div role="alert" className="grid gap-2"><p className="text-destructive">{message(job.error)}</p><Button className="justify-self-start" onClick={() => void job.refetch()} disabled={job.isFetching}>{t('extraction.retryPolling')}</Button></div>}
        {job.data?.error && <p role="alert" className="text-destructive">{t(`extraction.errors.${job.data.error.code}`, { defaultValue: t('extraction.errors.unknown') })}</p>}
      </div>}
      {result && <div className="grid min-w-0 gap-5 border-t border-border pt-5">
        <section className="grid min-w-0 gap-4 rounded-lg border border-border bg-background p-4 sm:p-5" aria-label={t('extraction.preview')}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-lg font-semibold">{t('extraction.preview')}</h3>
            {result.synthetic && <span className="inline-flex items-center rounded-full border border-primary/30 bg-primary/10 px-3 py-1 text-xs font-semibold text-foreground">{t('extraction.synthetic')}</span>}
          </div>
          <dl className="grid min-w-0 gap-4 text-sm sm:grid-cols-2 xl:grid-cols-4">
            <div className="min-w-0 sm:col-span-2"><dt className="text-muted-foreground">{t('extraction.datasetId')}</dt><dd className="mt-1 break-all font-mono text-xs leading-6">{result.dataset_id}</dd></div>
            <div className="min-w-0"><dt className="text-muted-foreground">{t('extraction.resultSource')}</dt><dd className="mt-1 break-words font-medium">{result.connection_id}</dd></div>
            <div className="min-w-0"><dt className="text-muted-foreground">{t('extraction.mapping')}</dt><dd className="mt-1 break-words font-medium">{result.mapping_id} / {result.mapping_revision}</dd></div>
          </dl>
          <dl className="grid min-w-0 grid-cols-2 gap-3 lg:grid-cols-4">
            <div className="rounded-md bg-muted p-3"><dt className="text-xs text-muted-foreground">{t('extraction.resultRows')}</dt><dd className="mt-1 text-2xl font-semibold tabular-nums">{result.coverage.row_count.toLocaleString()}</dd></div>
            <div className="rounded-md bg-muted p-3"><dt className="text-xs text-muted-foreground">{t('extraction.resultNulls')}</dt><dd className="mt-1 text-2xl font-semibold tabular-nums">{result.coverage.null_count.toLocaleString()}</dd></div>
            <div className="min-w-0 rounded-md bg-muted p-3"><dt className="text-xs text-muted-foreground">{t('extraction.resultFirst')}</dt><dd className="mt-2 break-words text-sm font-medium tabular-nums">{result.coverage.first_datetime.replace('T', ' ')}</dd></div>
            <div className="min-w-0 rounded-md bg-muted p-3"><dt className="text-xs text-muted-foreground">{t('extraction.resultLast')}</dt><dd className="mt-2 break-words text-sm font-medium tabular-nums">{result.coverage.last_datetime.replace('T', ' ')}</dd></div>
          </dl>
          <p className="max-w-4xl text-xs leading-relaxed text-muted-foreground">{t('extraction.previewHelp')}</p>
        </section>
        <div className="min-w-0 rounded-lg border border-border bg-background p-4 sm:p-5">
          <Suspense fallback={<p role="status">{t('extraction.chart.loading')}</p>}>
            <ExtractionChart key={result.dataset_id} result={result} />
          </Suspense>
        </div>
      </div>}
    </Card>
  )
}
