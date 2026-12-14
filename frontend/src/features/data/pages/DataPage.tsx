import { useState, type FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { ApiError } from '@/lib/api/client'
import { testConnection } from '@/features/data/api/connections'
import { useToast } from '@/lib/zustand/toast-store'
import { ExtractionPanel } from '../components/ExtractionPanel'

export function DataPage() {
  const { t } = useTranslation()
  const [profile, setProfile] = useState('')
  const notify = useToast((state) => state.notify)
  const connection = useMutation({
    mutationFn: testConnection,
    retry: false,
    onSuccess: (data) => notify({
      key: 'connection.notificationSuccess', values: { profile: data.connection_id },
    }, 'success'),
    onError: (error) => notify({
      key: `connection.errors.${error instanceof ApiError ? error.code : 'network_error'}`,
      fallbackKey: 'connection.errors.unknown',
    }, 'error'),
  })
  const errorKey = connection.error instanceof ApiError ? connection.error.code : 'network_error'

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!connection.isPending) connection.mutate(profile.trim())
  }

  return (
    <div className="grid gap-7">
      <h1>{t('nav.data')}</h1>
      <Card className="grid max-w-3xl gap-4" aria-labelledby="connection-title">
        <h2 id="connection-title">{t('connection.title')}</h2>
        <p className="text-muted-foreground">{t('connection.description')}</p>
        <form className="grid gap-4" onSubmit={submit} aria-busy={connection.isPending}>
          <div className="grid gap-2">
            <label htmlFor="connection-profile">{t('connection.profile')}</label>
            <input id="connection-profile" value={profile} disabled={connection.isPending}
              onChange={(event) => { setProfile(event.target.value); connection.reset() }}
              pattern="[a-z0-9][a-z0-9_-]{0,63}" maxLength={64}
              autoComplete="off" spellCheck={false} aria-describedby="connection-help"
              className="min-h-11 rounded-lg border border-input bg-background px-3 py-2" />
            <p id="connection-help" className="text-sm text-muted-foreground">{t('connection.help')}</p>
          </div>
          <Button type="submit" disabled={connection.isPending} className="justify-self-start disabled:opacity-60">
            {t(connection.isPending ? 'connection.testing' : 'connection.test')}
          </Button>
        </form>
        <div role="status" aria-live="polite">
          {connection.isPending && <p>{t('connection.testing')}</p>}
          {connection.isSuccess && <div className="grid gap-2">
            <p>{t('connection.success', { profile: connection.data.connection_id, engine: t(`connection.engines.${connection.data.engine}`) })}</p>
            <p className="text-sm text-muted-foreground">{t('connection.checks')}</p>
          </div>}
        </div>
        {connection.isError && <p role="alert" className="text-destructive">{t(`connection.errors.${errorKey}`, { defaultValue: t('connection.errors.unknown') })}</p>}
      </Card>
      {connection.isSuccess && <ExtractionPanel key={connection.data.connection_id} connectionId={connection.data.connection_id} />}
    </div>
  )
}
