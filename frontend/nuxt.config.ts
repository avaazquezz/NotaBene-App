// ─────────────────────────────────────────────────────────────────────────────
// NotaBene Frontend — nuxt.config.ts
// Branch 3: auth-frontend — SSR, Pinia, i18n, runtimeConfig
// ─────────────────────────────────────────────────────────────────────────────

export default defineNuxtConfig({
  devtools: { enabled: false },
  ssr: true,

  modules: ['@pinia/nuxt', '@nuxtjs/i18n'],

  css: ['~/assets/css/main.css'],

  i18n: {
    locales: [
      { code: 'fr', file: 'fr.json', name: 'Français' },
      { code: 'en', file: 'en.json', name: 'English' },
    ],
    defaultLocale: 'fr',
    lazy: true,
    langDir: 'locales/',
    strategy: 'no_prefix',
  },

  runtimeConfig: {
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE || process.env.BACKEND_URL || 'http://localhost:8000',
    },
  },
})
