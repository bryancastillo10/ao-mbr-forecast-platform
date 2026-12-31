import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { ApiError } from '@/lib/api/client'
import { usePreparationStore } from '@/lib/zustand/preparation-store'
import { useRawDatasetWorkflow } from '../use-raw-dataset-workflow'

export function RawDatasetProgress() {
  const { t } = useTranslation()
  const { run, job } = useRawDatasetWorkflow()
  const datasetId = usePreparationStore((state) => state.selectedRawDatasetId)
  const retry = usePreparationStore((state) => state.retry)
  const reset = usePreparationStore((state) => state.reset)
  if (!run) return null
  const code = job.isError ? (job.error instanceof ApiError ? job.error.code : 'network_error') : run.errorCode
  return <Card className="grid gap-4" aria-labelledby="raw-progress-title">
    <h2 id="raw-progress-title">{t('rawDataset.progressTitle')}</h2>
    <p className="text-sm">{t('rawDataset.progress', { count: run.parents.length, total: run.requests.length })}</p>
    <p className="text-sm break-words">{run.requests[0].connection_id} · {run.requests[0].mapping_id} / {run.requests[0].mapping_revision}</p>
    <p className="text-sm">{run.requests[0].start} – {run.requests[0].end}</p>
    <ul className="flex flex-wrap gap-2 text-xs" aria-label={t('rawDataset.summary')}>
      {run.requests.map((r) => <li key={r.parameter_id} className="rounded-md bg-muted px-3 py-2 font-mono">{r.parameter_id}</li>)}
    </ul>
    <p role="status">{t(`rawDataset.phase.${run.phase}`)} · {t(`extraction.status.${run.status === 'polling' ? job.data?.status ?? 'loading' : run.status === 'ready' || run.status === 'submitting' ? 'queued' : run.status}`)}</p>
    {run.jobId && <p className="break-all text-sm">{t('extraction.jobId')}: {run.jobId}</p>}
    {code && <p role="alert" className="text-destructive">{t(`rawDataset.errors.${code}`, { defaultValue: t(`extraction.errors.${code}`, { defaultValue: t('rawDataset.errors.unknown') }) })}</p>}
    {job.isError && <Button className="justify-self-start" disabled={job.isFetching} onClick={() => void job.refetch()}>{t('extraction.retryPolling')}</Button>}
    {run.status === 'failed' && <Button className="justify-self-start" onClick={retry}>{t('rawDataset.retry')}</Button>}
    {datasetId && <div className="grid gap-2 border-t border-border pt-4">
      <h3 className="font-semibold">{t('rawDataset.cleaningTitle')}</h3>
      <p className="break-all font-mono text-sm">{datasetId}</p>
      <p className="text-sm text-muted-foreground">{t('rawDataset.cleaningHelp')}</p>
    </div>}
    {(run.status === 'failed' || run.status === 'completed' || job.isError) && <>
      {job.isError && <p className="text-sm text-muted-foreground">{t('rawDataset.leaveHelp')}</p>}
      <Button className="justify-self-start border-border bg-background text-foreground hover:bg-muted" onClick={reset}>{t('rawDataset.reset')}</Button>
    </>}
  </Card>
}
