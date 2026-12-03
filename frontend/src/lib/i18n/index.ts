import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import en from './locales/en.json'
import zhTW from './locales/zh-TW.json'

export type Language = 'en' | 'zh-TW'

export function normalizeLanguage(language?: string): Language {
  return language?.toLowerCase() === 'zh-tw' ? 'zh-TW' : 'en'
}

void i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, 'zh-TW': { translation: zhTW } },
  lng: normalizeLanguage(navigator.language),
  fallbackLng: 'en',
  supportedLngs: ['en', 'zh-TW'],
  interpolation: { escapeValue: false },
})

export default i18n
