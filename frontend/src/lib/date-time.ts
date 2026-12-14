// Calendar dates represent source-local calendar days, not browser-local instants.
// A fixed calendar zone prevents DST and browser timezone changes from shifting them.
export function pickerDay(value: string): Date | undefined {
  if (!value) return undefined
  const date = new Date(`${value.slice(0, 10)}T12:00:00Z`)
  return Number.isNaN(date.getTime()) ? undefined : date
}

export function pickerValue(day: Date, time: string): string {
  const year = String(day.getUTCFullYear()).padStart(4, '0')
  const month = String(day.getUTCMonth() + 1).padStart(2, '0')
  const date = String(day.getUTCDate()).padStart(2, '0')
  return `${year}-${month}-${date}T${time.slice(0, 5)}:00`
}
