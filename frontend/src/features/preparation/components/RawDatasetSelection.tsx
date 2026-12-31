import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Search } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { Catalog } from '@/features/data/api/extractions'
import { localDatetime } from '@/features/data/api/extractions'
import { DateTimePicker } from '@/components/ui/date-time-picker'
import { usePreparationStore } from '@/lib/zustand/preparation-store'

export function RawDatasetSelection({ catalog, disabled }: { catalog: Catalog; disabled: boolean }) {
  const { t } = useTranslation()
  const id = useId()
  const [search, setSearch] = useState('')
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [rangeError, setRangeError] = useState(false)
  const begin = usePreparationStore((state) => state.begin)
  const reset = usePreparationStore((state) => state.reset)
  const selected = catalog.parameters.filter((parameter) => selectedIds.includes(parameter.parameter_id))
  const query = search.trim().toLocaleLowerCase()
  const visible = catalog.parameters.filter((parameter) =>
    [parameter.parameter_id, parameter.alias, parameter.description, parameter.unit ?? '']
      .some((value) => value.toLocaleLowerCase().includes(query)),
  )

  function toggle(parameterId: string) {
    reset()
    setSelectedIds((current) => current.includes(parameterId)
      ? current.filter((value) => value !== parameterId)
      : [...current, parameterId])
  }

  return (
    <section className="grid gap-4 rounded-lg border border-border bg-background p-4 sm:p-5" aria-labelledby={`${id}-title`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 id={`${id}-title`} className="text-lg font-semibold">{t('rawDataset.title')}</h3>
      </div>
      <p className="text-sm text-muted-foreground">{t('rawDataset.description')}</p>
      <p className="wrap-break-word text-sm text-muted-foreground">
        {t('rawDataset.source', { connection: catalog.connection_id, mapping: catalog.mapping_id, revision: catalog.mapping_revision })}
      </p>
      <fieldset disabled={disabled} className="grid min-w-0 gap-4 disabled:opacity-60" aria-describedby={`${id}-help`}>
        <legend className="sr-only">{t('rawDataset.sensors')}</legend>
        <label className="grid gap-2">
          <span className="text-sm font-medium">{t('rawDataset.search')}</span>
          <span className="relative">
            <Search aria-hidden="true" className="absolute top-3 left-3 size-5 text-muted-foreground" />
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)}
              className="min-h-11 w-full rounded-lg border border-input bg-background py-2 pr-3 pl-10" />
          </span>
        </label>
        <div className="flex flex-wrap items-center gap-3">
          <Button className="border-border bg-background text-foreground hover:bg-muted" disabled={visible.length === 0 || visible.every((p) => selectedIds.includes(p.parameter_id))}
            onClick={() => { reset(); setSelectedIds((current) => [...new Set([...current, ...visible.map((p) => p.parameter_id)])]) }}>
            {t('rawDataset.selectVisible')}
          </Button>
          <Button className="border-border bg-background text-foreground hover:bg-muted" disabled={selected.length === 0} onClick={() => { reset(); setSelectedIds([]) }}>
            {t('rawDataset.clear')}
          </Button>
          <p role="status" className="text-sm text-muted-foreground">{t('rawDataset.count', { count: selected.length, total: catalog.parameters.length })}</p>
        </div>
        <div className="grid max-h-96 gap-3 overflow-y-auto p-1 sm:grid-cols-2 xl:grid-cols-3">
          {visible.map((parameter) => {
            const checked = selectedIds.includes(parameter.parameter_id)
            return (
              <label key={parameter.parameter_id} className={`flex min-w-0 cursor-pointer items-start gap-3 rounded-lg border p-4 transition-colors focus-within:ring-2 focus-within:ring-ring ${checked ? 'border-primary bg-primary/5' : 'border-border hover:bg-muted'}`}>
                <input type="checkbox" checked={checked} onChange={() => toggle(parameter.parameter_id)} className="mt-1 size-5 shrink-0 accent-primary" />
                <span className="grid min-w-0 gap-1">
                  <span className="wrap-break-word font-semibold">{parameter.alias}</span>
                  {parameter.parameter_id !== parameter.alias && <span className="break-all font-mono text-xs text-muted-foreground">{parameter.parameter_id}</span>}
                  <span className="wrap-break-word text-sm text-muted-foreground">{parameter.description}</span>
                  <span className="text-xs text-muted-foreground">{parameter.unit ?? t('extraction.unspecifiedUnit')}</span>
                </span>
              </label>
            )
          })}
        </div>
        {visible.length === 0 && <p role="status" className="text-sm text-muted-foreground">{t(catalog.parameters.length === 0 ? 'rawDataset.empty' : 'rawDataset.noMatches')}</p>}
      </fieldset>
      <div className="grid gap-3 border-t border-border pt-4">
        <h4 className="font-semibold">{t('rawDataset.summary')}</h4>
        {selected.length > 0 ? <ul className="flex flex-wrap gap-2" aria-label={t('rawDataset.summary')}>
          {selected.map((parameter) => <li key={parameter.parameter_id} className="rounded-md bg-muted px-3 py-2 font-mono text-xs">{parameter.alias}</li>)}
        </ul> : <p className="text-sm text-muted-foreground">{t('rawDataset.none')}</p>}
        <p id={`${id}-help`} className="text-sm text-muted-foreground">{t('rawDataset.help')}</p>
        <div className="grid gap-4 sm:grid-cols-2">
          <DateTimePicker label={t('extraction.start')} value={start} disabled={disabled} onChange={(value) => { reset(); setStart(value); setRangeError(false) }} />
          <DateTimePicker label={t('extraction.end')} value={end} disabled={disabled} onChange={(value) => { reset(); setEnd(value); setRangeError(false) }} />
        </div>
        <p className="text-sm text-muted-foreground">{t('extraction.timeHelp')}</p>
        {selected.length > 30 && <p role="alert" className="text-destructive">{t('rawDataset.limit')}</p>}
        {rangeError && <p role="alert" className="text-destructive">{t('extraction.rangeError')}</p>}
        <Button disabled={disabled || !start || !end || selected.length === 0 || selected.length > 30} aria-describedby={`${id}-help`} className="justify-self-start"
          onClick={() => {
            const from = localDatetime(start), to = localDatetime(end)
            if (from > to) { setRangeError(true); return }
            begin(selected.map((p) => ({ connection_id: catalog.connection_id, mapping_id: catalog.mapping_id,
              mapping_revision: catalog.mapping_revision, parameter_id: p.parameter_id, start: from, end: to })))
          }}>{t('rawDataset.create')}</Button>
      </div>
    </section>
  )
}
