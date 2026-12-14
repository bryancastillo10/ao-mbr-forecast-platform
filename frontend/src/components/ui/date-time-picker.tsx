import { useId, useState } from 'react'
import { CalendarIcon } from 'lucide-react'
import { enUS, zhTW } from 'react-day-picker/locale'
import { useTranslation } from 'react-i18next'
import { Calendar } from './calendar'
import { Button } from './button'
import { Popover, PopoverContent, PopoverTrigger, PopoverClose } from './popover'
import { pickerDay, pickerValue } from '@/lib/date-time'

type Props = { label: string; value: string; onChange: (value: string) => void; disabled?: boolean }

export function DateTimePicker({ label, value, onChange, disabled = false }: Props) {
  const { t, i18n } = useTranslation()
  const [open, setOpen] = useState(false)
  const id = useId()
  const day = pickerDay(value)
  const time = value.slice(11).split(':')
  const locale = i18n.resolvedLanguage === 'zh-TW' ? zhTW : enUS

  function changeTime(index: number, part: string) {
    if (!day) return
    const parts = [time[0] || '00', time[1] || '00', time[2] || '00']
    parts[index] = part
    onChange(pickerValue(day, parts.join(':')))
  }

  return <div className="grid gap-2">
    <label htmlFor={id}>{label}</label>
    <Popover open={open && !disabled} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button id={id} disabled={disabled} aria-required="true" aria-describedby={`${id}-help`}
          className="w-full justify-start border-input bg-background text-left font-normal text-foreground hover:bg-muted disabled:opacity-60">
          <CalendarIcon className="size-4 shrink-0" aria-hidden="true" />
          <span>{value ? value.replace('T', ' ') : t('dateTime.choose')}</span>
        </Button>
      </PopoverTrigger>
      <PopoverContent aria-label={label} className="w-auto">
        <Calendar mode="single" required selected={day} onSelect={(date) => onChange(pickerValue(date, value.slice(11) || '00:00:00'))}
          defaultMonth={day} autoFocus timeZone="UTC" locale={locale} disabled={disabled} />
        <fieldset className="mt-3 grid grid-cols-3 gap-2 border-t border-border pt-3" disabled={disabled || !day}>
          <legend className="sr-only">{t('dateTime.time')}</legend>
          {(['hour', 'minute', 'second'] as const).map((part, index) => <label key={part} className="grid gap-1 text-xs">
            {t(`dateTime.${part}`)}
            <select className="min-h-11 rounded-md border border-input bg-background px-2 text-sm disabled:opacity-50"
              value={time[index] || '00'} onChange={(event) => changeTime(index, event.target.value)}>
              {Array.from({ length: index === 0 ? 24 : 60 }, (_, n) => String(n).padStart(2, '0')).map((n) => <option key={n} value={n}>{n}</option>)}
            </select>
          </label>)}
        </fieldset>
        <div className="mt-3 flex justify-between gap-2">
          <Button className="border-border bg-background text-foreground hover:bg-muted" onClick={() => onChange('')} disabled={disabled || !value}>{t('dateTime.clear')}</Button>
          <PopoverClose asChild><Button>{t('dateTime.done')}</Button></PopoverClose>
        </div>
      </PopoverContent>
    </Popover>
    <span id={`${id}-help`} className="sr-only">{t('dateTime.help')}</span>
  </div>
}
