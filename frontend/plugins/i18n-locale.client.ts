/**
 * Locale detection & restoration.
 *
 * Priority:
 *  1. localStorage  → user manually chose a language before
 *  2. navigator.language → detect browser language
 *     - Any French variant (fr, fr-FR, fr-BE, fr-CA …) → 'fr'
 *     - Any Spanish variant (es, es-ES, es-MX …) → 'es'
 *     - Everything else → 'en'
 *  3. Falls back to the app default ('fr') if nothing resolves
 */
export default defineNuxtPlugin({
  name: 'i18n-locale-restore',
  enforce: 'post',
  setup(nuxtApp) {
    // Defer locale switch until after hydration to avoid SSR/client mismatches.
    // The server always renders in 'fr' (defaultLocale); switching before hydration
    // completes produces "Hydration mismatch" warnings when the user's locale differs.
    nuxtApp.hook('app:mounted', async () => {
      const i18n = nuxtApp.$i18n as any

      const stored = localStorage.getItem('notabene_lang') as 'fr' | 'en' | 'es' | null

      if (stored === 'fr' || stored === 'en' || stored === 'es') {
        await i18n.setLocale(stored)
        return
      }

      // First visit — detect from browser
      const browserLang = navigator.language || (navigator.languages && navigator.languages[0]) || 'en'
      const lang = browserLang.toLowerCase()
      const locale: 'fr' | 'en' | 'es' = lang.startsWith('fr') ? 'fr' : lang.startsWith('es') ? 'es' : 'en'

      await i18n.setLocale(locale)
      localStorage.setItem('notabene_lang', locale)
    })
  },
})
