import type { ComponentProps } from 'react'
import { cn } from '@/lib/utils'

export function Button({ className, type = 'button', ...props }: ComponentProps<'button'>) {
  return (
    <button
      data-slot="button"
      type={type}
      className={cn('inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border border-transparent bg-primary px-3.5 py-2.5 text-sm font-semibold text-primary-foreground hover:bg-primary/90', className)}
      {...props}
    />
  )
}
