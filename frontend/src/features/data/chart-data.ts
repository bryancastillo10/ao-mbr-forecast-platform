import type { Result } from './api/extractions'

export type ChartPoint = { time: number; timestamp: string; value: number | null }

// Use a timezone-independent coordinate for the source's local clock, not an
// inferred UTC instant. Keep the original timestamp for the tooltip.
export function localClockCoordinate(timestamp: string): number {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?$/.exec(timestamp)
  if (!match) throw new Error('Invalid source timestamp')
  const [, year, month, day, hour, minute, second, fraction] = match
  const date = new Date(0)
  date.setUTCFullYear(Number(year), Number(month) - 1, Number(day))
  date.setUTCHours(Number(hour), Number(minute), Number(second), 0)
  return date.getTime() + (fraction ? Number(`0.${fraction}`) * 1000 : 0)
}

export function chartPoints(result: Result): ChartPoint[] {
  return result.preview.rows.map((row) => {
    const timestamp = row.datetime
    const value = row[result.parameter_id]
    if (typeof timestamp !== 'string' || (value !== null && (typeof value !== 'number' || !Number.isFinite(value)))) {
      throw new Error('Invalid chart data')
    }
    return { timestamp, time: localClockCoordinate(timestamp), value }
  })
}

export function clockTick(value: number): string {
  return new Date(value).toISOString().slice(5, 19).replace('T', ' ')
}
