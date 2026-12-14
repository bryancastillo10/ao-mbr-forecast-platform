import { expect, test } from 'bun:test'
import { chartPoints, clockTick, localClockCoordinate } from '../src/features/data/chart-data'
import type { Result } from '../src/features/data/api/extractions'
import en from '../src/lib/i18n/locales/en.json'
import zhTW from '../src/lib/i18n/locales/zh-TW.json'

function result(rows: Result['preview']['rows']): Result {
  return {
    connection_id: 'demo-source', mapping_id: 'demo-sensors', mapping_revision: '1',
    dataset_id: 'dataset', parameter_id: 'A1_Qin', engine: 'sqlite', synthetic: true, unit: 'm3/hour',
    coverage: { row_count: rows.length, null_count: 1, non_null_count: rows.length - 1, first_datetime: '2026-04-01T00:00:00', last_datetime: '2026-04-01T00:10:00' },
    preview: { columns: ['datetime', 'A1_Qin'], rows, truncated: false, limit: 20 },
  }
}

test('chart preserves NULLs, zero and irregular source intervals without filling', () => {
  const source = result([
    { datetime: '2026-04-01T00:00:00', A1_Qin: 0 },
    { datetime: '2026-04-01T00:01:00', A1_Qin: null },
    { datetime: '2026-04-01T00:10:00', A1_Qin: 3.75 },
  ])
  const points = chartPoints(source)
  expect(points.map((p) => p.value)).toEqual([0, null, 3.75])
  expect(points[2].time - points[1].time).toBe(9 * 60_000)
  expect(points[1].time - points[0].time).toBe(60_000)
  expect(source.preview.rows[1].A1_Qin).toBeNull()
})

test('local clock coordinates preserve source labels across date changes and fractions', () => {
  const time = localClockCoordinate('2026-04-01T23:59:59.123456')
  expect(clockTick(time)).toBe('04-01 23:59:59')
  expect(localClockCoordinate('2026-04-02T00:00:00') - localClockCoordinate('2026-04-01T23:59:59')).toBe(1000)
  expect(localClockCoordinate('2026-04-01T00:00:00.500000') - localClockCoordinate('2026-04-01T00:00:00')).toBe(500)
})

test('chart preserves empty and all-NULL previews, rejecting nonnumeric readings', () => {
  expect(chartPoints(result([]))).toEqual([])
  expect(chartPoints(result([{ datetime: '2026-04-01T00:00:00', A1_Qin: null }]))[0].value).toBeNull()
  expect(() => chartPoints(result([{ datetime: '2026-04-01T00:00:00', A1_Qin: '3.5' }]))).toThrow()
  expect(() => localClockCoordinate('2026-04-01T00:00:00Z')).toThrow()
})

test('chart labels are available in both supported languages', () => {
  expect(Object.keys(en.extraction.chart).sort()).toEqual(Object.keys(zhTW.extraction.chart).sort())
})
