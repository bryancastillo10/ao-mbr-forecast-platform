import { create } from 'zustand'

export type ToastMessage = {
  key: string
  values?: Record<string, string | number>
  fallbackKey?: string
}

export type Toast = {
  id: number
  variant: 'success' | 'error' | 'info'
  message: ToastMessage
}

type ToastState = {
  toasts: Toast[]
  notify: (message: ToastMessage, variant?: Toast['variant']) => number
  dismiss: (id: number) => void
}

let nextId = 0

// Ephemeral UI state only. Keep server responses and exceptions out of messages.
export const useToast = create<ToastState>((set) => ({
  toasts: [],
  notify: (message, variant = 'info') => {
    const id = ++nextId
    set((state) => ({ toasts: [...state.toasts, { id, message, variant }].slice(-5) }))
    return id
  },
  dismiss: (id) => set((state) => ({ toasts: state.toasts.filter((toast) => toast.id !== id) })),
}))
