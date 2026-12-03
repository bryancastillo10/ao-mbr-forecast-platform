import type { ComponentProps } from 'react'
import { cn } from '@/lib/utils'

export function Card({ className, ...props }: ComponentProps<'section'>) {
  return (
    <section
      data-slot="card"
      className={cn('min-w-0 rounded-lg border border-border bg-card p-4 text-card-foreground sm:p-5', className)}
      {...props}
    />
  )
}
