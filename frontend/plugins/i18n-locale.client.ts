/**
 * Restore persisted locale on every client-side navigation.
 *
 * @nuxtjs/i18n with strategy:'no_prefix' always starts with defaultLocale
 * on SSR. This plugin reads `notabene_lang` from localStorage and calls
 * setLocale() before the first render tick, so the UI never flashes in
 * the wrong language.
 */
export default defineNuxtPlugin({
  name: 'i18n-locale-restore',
  enforce: 'post',
  async setup(nuxtApp) {
    const stored = localStorage.getItem('notabene_lang') as 'fr' | 'en' | null
    if (stored === 'fr' || stored === 'en') {
      const i18n = nuxtApp.$i18n as any
      await i18n.setLocale(stored)
    }
  },
})
