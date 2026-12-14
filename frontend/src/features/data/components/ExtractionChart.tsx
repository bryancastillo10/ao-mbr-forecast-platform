import { useId } from 'react'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useTranslation } from 'react-i18next'
import type { Result } from '../api/extractions'
import { chartPoints, clockTick, type ChartPoint } from '../chart-data'

export function ExtractionChart({ result }: { result: Result }) {
  const { t } = useTranslation()
  const titleId = useId()
  const descriptionId = useId()
  let points: ChartPoint[]
  try {
    points = chartPoints(result)
  } catch {
    return <p role="alert" className="text-destructive">{t('extraction.chart.invalid')}</p>
  }
  const unit = result.unit ?? t('extraction.unspecifiedUnit')
  const hasValues = points.some((point) => point.value !== null)
  const first = points[0]?.time
  const last = points.at(-1)?.time

  return (
    <section className="grid min-w-0 gap-3" aria-labelledby={titleId} aria-describedby={descriptionId}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 id={titleId} className="text-lg font-semibold">{t('extraction.chart.title', { parameter: result.parameter_id })}</h3>
        <span className="inline-flex items-center gap-2 rounded-md bg-muted px-3 py-1.5 text-xs font-medium"><span aria-hidden="true" className="h-0.5 w-5 bg-primary" />{result.parameter_id} · {unit}</span>
      </div>
      <p id={descriptionId} className="text-sm text-muted-foreground">{t('extraction.chart.description', { shown: points.length, total: result.coverage.row_count })}</p>
      {result.preview.truncated && <p className="rounded-md bg-muted px-3 py-2 text-sm font-medium">{t('extraction.chart.limited')} {t('extraction.truncated', { count: points.length })}</p>}
      {hasValues ? <div className="mt-2 h-72 min-w-0 w-full text-muted-foreground sm:h-96">
        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
          <LineChart data={points} margin={{ top: 12, right: 20, bottom: 28, left: 8 }} accessibilityLayer>
            <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" />
            <XAxis dataKey="time" type="number" scale="time"
              domain={first === last && first !== undefined ? [first - 1000, first + 1000] : ['dataMin', 'dataMax']}
              tickFormatter={clockTick} minTickGap={45} tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }}
              stroke="var(--border)" label={{ value: t('extraction.chart.time'), position: 'bottom', fill: 'var(--muted-foreground)', fontSize: 12 }} />
            <YAxis width={70} domain={['auto', 'auto']} tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} stroke="var(--border)" />
            <Tooltip filterNull={false} content={({ active, payload }) => {
              const point = payload?.[0]?.payload
              if (!active || !point) return null
              return <div className="rounded-lg border border-border bg-popover p-3 text-sm text-popover-foreground shadow-lg">
                <p>{point.timestamp}</p>
                <p>{result.parameter_id}: {point.value === null ? t('extraction.null') : point.value} {unit}</p>
              </div>
            }} />
            <Line type="linear" dataKey="value" name={result.parameter_id} stroke="var(--primary)" strokeWidth={2}
              connectNulls={false} dot={{ r: 3, fill: 'var(--primary)' }} activeDot={{ r: 5 }} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div> : <p role="status">{t('extraction.chart.empty')}</p>}
    </section>
  )
}
