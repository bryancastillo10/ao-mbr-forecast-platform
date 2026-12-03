import { create } from 'zustand'

export type Workspace = 'overview' | 'data' | 'preparation' | 'experiments' | 'predictions' | 'history'

type WorkbenchState = {
  workspace: Workspace
  setWorkspace: (workspace: Workspace) => void
}

// Presentation state only. Datasets, jobs and model records belong to the backend.
export const useWorkbenchStore = create<WorkbenchState>((set) => ({
  workspace: 'overview',
  setWorkspace: (workspace) => set({ workspace }),
}))
