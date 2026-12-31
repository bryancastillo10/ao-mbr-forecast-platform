import { create } from 'zustand'
import type { ExtractionRequest } from '@/features/data/api/extractions'

export type PreparationRun = {
  attempt: number
  requests: ExtractionRequest[]
  parents: string[]
  phase: 'extraction' | 'assembly'
  status: 'ready' | 'submitting' | 'polling' | 'failed' | 'completed'
  jobId: string | null
  errorCode: string | null
}

type PreparationState = {
  selectedRawDatasetId: string | null
  run: PreparationRun | null
  begin: (requests: ExtractionRequest[]) => void
  update: (expected: PreparationRun, patch: Partial<PreparationRun>) => void
  complete: (expected: PreparationRun, datasetId: string) => void
  retry: () => void
  reset: () => void
}

// Session-only workflow references. Dataset values and job responses stay in React Query/backend storage.
export const usePreparationStore = create<PreparationState>((set) => ({
  selectedRawDatasetId: null,
  run: null,
  begin: (requests) => set({ selectedRawDatasetId: null, run: {
    attempt: 0, requests: requests.map((r) => ({ ...r })), parents: [], phase: 'extraction',
    status: 'ready', jobId: null, errorCode: null,
  } }),
  update: (expected, patch) => set((state) => state.run === expected ? { run: { ...expected, ...patch } } : state),
  complete: (expected, datasetId) => set((state) => state.run === expected
    ? { selectedRawDatasetId: datasetId, run: { ...expected, status: 'completed' } } : state),
  retry: () => set((state) => state.run?.status === 'failed' ? { run: {
    ...state.run, attempt: state.run.attempt + 1, status: 'ready', jobId: null, errorCode: null,
  } } : state),
  reset: () => set({ run: null, selectedRawDatasetId: null }),
}))
