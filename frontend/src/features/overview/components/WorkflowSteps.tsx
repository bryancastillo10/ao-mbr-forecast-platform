import { useTranslation } from 'react-i18next'

const steps = ['connect', 'prepare', 'train', 'predict'] as const

export function WorkflowSteps() {
  const { t } = useTranslation()

  return (
    <ol className="grid list-none grid-cols-2 gap-4 lg:grid-cols-4" aria-label={t('steps.label')}>
      {steps.map((step, index) => (
        <li className="flex items-baseline gap-2.5 border-t-2 border-border pt-3 text-sm text-muted-foreground aria-[current=step]:border-primary aria-[current=step]:text-foreground" key={step} aria-current={index === 0 ? 'step' : undefined}>
          <span className="text-xs tabular-nums" aria-hidden="true">{String(index + 1).padStart(2, '0')}</span>
          <span>{t(`steps.${step}`)}</span>
          {index === 0 && <span className="sr-only">{t('steps.current')}</span>}
        </li>
      ))}
    </ol>
  )
}
