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
      <h3 id={titleId} className="font-semibold">{t('extraction.chart.title', { parameter: result.parameter_id })}</h3>
      <p id={descriptionId} className="text-sm text-muted-foreground">{t('extraction.chart.description', { shown: points.length, total: result.coverage.row_count })}</p>
      {result.preview.truncated && <p className="text-sm font-semibold">{t('extraction.chart.limited')}</p>}
      <p className="text-sm">{result.parameter_id} · {unit}</p>
      {hasValues ? <div className="h-80 min-w-0 w-full text-muted-foreground">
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
