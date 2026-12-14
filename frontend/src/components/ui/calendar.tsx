import type { ComponentProps } from 'react'
import { ChevronLeft, ChevronRight, ChevronDown } from 'lucide-react'
import { DayPicker } from 'react-day-picker'
import { cn } from '@/lib/utils'

// shadcn-style DayPicker composition, adapted to the installed v10 class names.
export function Calendar({ className, classNames, components, showOutsideDays = true, ...props }: ComponentProps<typeof DayPicker>) {
  return <DayPicker data-slot="calendar" showOutsideDays={showOutsideDays}
    className={cn('relative w-fit p-1', className)}
    classNames={{
      months: 'relative flex flex-col gap-4', month: 'flex flex-col gap-2',
      nav: 'absolute inset-x-0 top-0 flex justify-between',
      button_previous: 'z-10 flex size-9 items-center justify-center rounded-md hover:bg-muted disabled:opacity-40',
      button_next: 'z-10 flex size-9 items-center justify-center rounded-md hover:bg-muted disabled:opacity-40',
      month_caption: 'mx-9 flex h-9 items-center justify-center text-sm font-semibold',
      caption_label: 'px-1',
      month_grid: 'w-full border-collapse',
      weekdays: 'flex', weekday: 'w-9 text-center text-xs font-normal text-muted-foreground',
      week: 'mt-1 flex', day: 'relative size-9 p-0 text-center text-sm',
      day_button: 'flex size-9 items-center justify-center rounded-md hover:bg-muted aria-selected:bg-primary aria-selected:text-primary-foreground',
      selected: '[&>button]:bg-primary [&>button]:text-primary-foreground',
      today: '[&>button]:ring-1 [&>button]:ring-ring',
      outside: 'text-muted-foreground opacity-60', disabled: 'opacity-40', hidden: 'invisible',
      ...classNames,
    }}
    components={{
      Chevron: ({ orientation, className }) => {
        const Icon = orientation === 'left' ? ChevronLeft : orientation === 'right' ? ChevronRight : ChevronDown
        return <Icon aria-hidden="true" className={cn('size-4', className)} />
      }, ...components,
    }} {...props} />
}
