import { useEffect } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { ApiError } from '@/lib/api/client'
import { usePreparationStore, type PreparationRun } from '@/lib/zustand/preparation-store'
import { getJob, isActiveJob, submitExtraction } from '@/features/data/api/extractions'
import { assemblyJobOptions, submitRawDataset } from './api/raw-datasets'
import { advanceRun } from './advance-run'

export function useRawDatasetWorkflow() {
  const run = usePreparationStore((state) => state.run)
  const update = usePreparationStore((state) => state.update)
  const submission = useMutation({
    mutationFn: (current: PreparationRun) => current.phase === 'extraction'
      ? submitExtraction(current.requests[current.parents.length])
      : submitRawDataset(current.parents),
    retry: false,
    onSuccess: (accepted, current) => update(current, { status: 'polling', jobId: accepted.job_id }),
    onError: (error, current) => update(current, { status: 'failed', errorCode: error instanceof ApiError ? error.code : 'network_error' }),
  })
  const { mutate } = submission
  const extraction = useQuery({
    queryKey: ['extraction-job', run?.phase === 'extraction' ? run.jobId : null],
    queryFn: ({ signal }) => getJob(run!.jobId!, signal),
    enabled: run?.phase === 'extraction' && run.status === 'polling',
    retry: false, staleTime: 0, refetchOnReconnect: false, refetchOnMount: false,
    refetchInterval: (query) => query.state.status !== 'error' && (!query.state.data || isActiveJob(query.state.data.status)) ? 1000 : false,
  })
  const assembly = useQuery(assemblyJobOptions(run?.phase === 'assembly' && run.status === 'polling' ? run.jobId : null))
  const job = run?.phase === 'assembly' ? assembly : extraction

  useEffect(() => {
    if (run?.status !== 'ready' || usePreparationStore.getState().run !== run) return
    const claimed: PreparationRun = { ...run, status: 'submitting' }
    update(run, claimed)
    // Read the claimed identity so late callbacks cannot update a replacement run.
    mutate(usePreparationStore.getState().run!)
  }, [run, update, mutate])

  useEffect(() => {
    if (run && job.data && !job.isError) advanceRun(run, job.data)
  }, [run, job.data, job.isError])

  return { run, job, assembly }
}
