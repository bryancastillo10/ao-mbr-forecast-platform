import { expect, test } from 'bun:test'
import { pickerDay, pickerValue } from '../src/lib/date-time'
import en from '../src/lib/i18n/locales/en.json'
import zhTW from '../src/lib/i18n/locales/zh-TW.json'

test('calendar selections retain source-local days and minute precision', () => {
  for (const value of ['2026-04-01T00:00:00', '2026-04-01T23:59:00', '2028-02-29T12:34:00', '2026-03-08T02:30:00']) {
    expect(pickerValue(pickerDay(value)!, value.slice(11))).toBe(value)
  }
})

test('changing a calendar day preserves the selected time without adding offsets', () => {
  const day = new Date('2026-04-02T00:00:00Z')
  expect(pickerValue(day, '00:10')).toBe('2026-04-02T00:10:00')
  expect(pickerValue(day, '00:10:25')).toBe('2026-04-02T00:10:00')
  expect(pickerDay('')).toBeUndefined()
  expect(pickerDay('invalid')).toBeUndefined()
})

test('date and time controls have both supported translations', () => {
  expect(Object.keys(en.dateTime).sort()).toEqual(Object.keys(zhTW.dateTime).sort())
})
