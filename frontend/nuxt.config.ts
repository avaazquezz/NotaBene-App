// ─────────────────────────────────────────────────────────────────────────────
// NotaBene Frontend — nuxt.config.ts
// Branch 3: auth-frontend — SSR, Pinia, i18n, runtimeConfig
// ─────────────────────────────────────────────────────────────────────────────

export default defineNuxtConfig({
  devtools: { enabled: false },
  ssr: true,

  modules: ['@pinia/nuxt', '@nuxtjs/i18n'],

  components: {
    dirs: [{ path: '~/components', pathPrefix: false }],
  },

  css: ['~/assets/css/main.css', '~/assets/css/admin.css'],

  i18n: {
    locales: [
      { code: 'fr', file: 'fr.json', name: 'Français' },
      { code: 'en', file: 'en.json', name: 'English' },
    ],
    defaultLocale: 'fr',
    lazy: true,
    langDir: 'locales/',
    strategy: 'no_prefix',
    restructureDir: false,
    bundle: {
      optimizeTranslationDirective: false,
    },
  },

  runtimeConfig: {
    // Server-side only (SSR uses Docker internal network)
    apiInternalUrl: process.env.NUXT_API_INTERNAL_URL || 'http://localhost:8000',
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE || 'http://localhost:8000',
    },
  },
})
