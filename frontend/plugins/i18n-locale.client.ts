/**
 * Locale detection & restoration.
 *
 * Priority:
 *  1. localStorage  → user manually chose a language before
 *  2. navigator.language → detect browser language
 *     - Any French variant (fr, fr-FR, fr-BE, fr-CA …) → 'fr'
 *     - Everything else → 'en'
 *  3. Falls back to the app default ('fr') if nothing resolves
 */
export default defineNuxtPlugin({
  name: 'i18n-locale-restore',
  enforce: 'post',
  async setup(nuxtApp) {
    const i18n = nuxtApp.$i18n as any

    const stored = localStorage.getItem('notabene_lang') as 'fr' | 'en' | null

    if (stored === 'fr' || stored === 'en') {
      await i18n.setLocale(stored)
      return
    }

    // First visit — detect from browser
    const browserLang = navigator.language || (navigator.languages && navigator.languages[0]) || 'en'
    const locale: 'fr' | 'en' = browserLang.toLowerCase().startsWith('fr') ? 'fr' : 'en'

    await i18n.setLocale(locale)
    localStorage.setItem('notabene_lang', locale)
  },
})
