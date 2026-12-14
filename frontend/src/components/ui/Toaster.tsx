import { useEffect, useState } from 'react'
import { CircleCheck, CircleAlert, Info, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useToast, type Toast } from '@/lib/zustand/toast-store'

function ToastItem({ toast }: { toast: Toast }) {
  const { t } = useTranslation()
  const dismiss = useToast((state) => state.dismiss)
  const [hovered, setHovered] = useState(false)
  const [focused, setFocused] = useState(false)
  const Icon = toast.variant === 'success' ? CircleCheck : toast.variant === 'error' ? CircleAlert : Info

  useEffect(() => {
    // Errors remain available until dismissed. Give readers time while interacting.
    if (toast.variant === 'error' || hovered || focused) return
    const timeout = window.setTimeout(() => dismiss(toast.id), 6000)
    return () => window.clearTimeout(timeout)
  }, [dismiss, toast.id, toast.variant, hovered, focused])

  return (
    <li className="pointer-events-auto flex items-start gap-3 rounded-lg border border-border bg-card p-4 text-card-foreground shadow-lg"
      onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}
      onFocus={() => setFocused(true)}
      onBlur={(event) => { if (!event.currentTarget.contains(event.relatedTarget)) setFocused(false) }}>
      <Icon aria-hidden="true" className={`mt-0.5 size-5 shrink-0 ${toast.variant === 'error' ? 'text-destructive' : 'text-primary'}`} />
      <p className="min-w-0 flex-1 break-words text-sm">
        <span className="font-semibold">{t(`notifications.${toast.variant}`)}: </span>
        {t(toast.message.key, { ...toast.message.values, defaultValue: t(toast.message.fallbackKey ?? 'notifications.fallback') })}
      </p>
      <button type="button" onClick={() => dismiss(toast.id)} aria-label={t('notifications.dismiss')}
        className="-m-2 inline-flex size-11 shrink-0 items-center justify-center rounded-lg hover:bg-muted">
        <X aria-hidden="true" className="size-4" />
      </button>
    </li>
  )
}

export function Toaster() {
  const { t } = useTranslation()
  const toasts = useToast((state) => state.toasts)
  return (
    <section aria-label={t('notifications.label')} className="pointer-events-none fixed inset-x-4 bottom-4 z-50 sm:left-auto sm:w-96">
      <ul aria-live="polite" aria-relevant="additions" className="grid gap-3">
        {toasts.map((toast) => <ToastItem key={toast.id} toast={toast} />)}
      </ul>
    </section>
  )
}
