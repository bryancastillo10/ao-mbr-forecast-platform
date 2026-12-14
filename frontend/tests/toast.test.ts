import { afterEach, expect, test } from 'bun:test'
import { useToast } from '../src/lib/zustand/toast-store'
import en from '../src/lib/i18n/locales/en.json'
import zhTW from '../src/lib/i18n/locales/zh-TW.json'

afterEach(() => useToast.setState({ toasts: [] }))

test('notifications are shared and dismissing one preserves the others', () => {
  const { notify, dismiss } = useToast.getState()
  const success = notify({ key: 'connection.notificationSuccess', values: { profile: 'demo-source' } }, 'success')
  const error = notify({ key: 'connection.errors.unknown' }, 'error')
  dismiss(success)
  expect(useToast.getState().toasts).toEqual([
    { id: error, variant: 'error', message: { key: 'connection.errors.unknown' } },
  ])
  dismiss(success)
  expect(useToast.getState().toasts).toHaveLength(1)
})

test('notification queue is bounded and retains the latest five messages', () => {
  const ids = Array.from({ length: 7 }, () => useToast.getState().notify({ key: 'notifications.fallback' }))
  expect(useToast.getState().toasts.map((toast) => toast.id)).toEqual(ids.slice(-5))
  expect(useToast.getState().toasts.every((toast) => toast.variant === 'info')).toBe(true)
})

test('notification labels and connection messages exist in both locales', () => {
  expect(Object.keys(en.notifications).sort()).toEqual(Object.keys(zhTW.notifications).sort())
  expect(en.connection.notificationSuccess).toContain('{{profile}}')
  expect(zhTW.connection.notificationSuccess).toContain('{{profile}}')
})
