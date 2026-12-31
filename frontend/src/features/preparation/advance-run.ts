import { isActiveJob, type Job } from '@/features/data/api/extractions'
import { usePreparationStore, type PreparationRun } from '@/lib/zustand/preparation-store'
import type { AssemblyJob } from './api/raw-datasets'

export function advanceRun(run: PreparationRun, job: Job | AssemblyJob) {
  if (usePreparationStore.getState().run !== run || run.status !== 'polling' || job.job_id !== run.jobId || isActiveJob(job.status)) return
  const { update, complete } = usePreparationStore.getState()
  const invalid = () => update(run, { status: 'failed', errorCode: 'invalid_response' })
  if (job.status !== 'completed') {
    update(run, { status: 'failed', errorCode: job.error?.code ?? 'unknown' })
    return
  }
  const result = job.result
  if (!result) { invalid(); return }
  if (run.phase === 'extraction' && 'parameter_id' in result) {
    const request = run.requests[run.parents.length]
    if (result.parameter_id !== request.parameter_id || result.connection_id !== request.connection_id ||
      result.mapping_id !== request.mapping_id || result.mapping_revision !== request.mapping_revision) {
      invalid()
      return
    }
    const parents = [...run.parents, result.dataset_id]
    update(run, { parents, phase: parents.length === run.requests.length ? 'assembly' : 'extraction', status: 'ready', jobId: null })
  } else if (run.phase === 'assembly' && 'parents' in result) {
    if (result.parents.length !== run.parents.length || result.parents.some((p, i) => p.dataset_id !== run.parents[i]) ||
      result.parameters.length !== run.requests.length || result.parameters.some((p, i) => p.parameter_id !== run.requests[i].parameter_id)) {
      invalid()
      return
    }
    complete(run, result.dataset_id)
  } else invalid()
}
